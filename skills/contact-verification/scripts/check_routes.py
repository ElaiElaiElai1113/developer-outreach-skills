"""Review public job-inquiry routes against private history. Never sends mail."""
import argparse
from collections import Counter
import csv
from datetime import date
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

# A deliberately narrow subset for ordinary employer addresses. Other formats
# need human review and are never silently rewritten.
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
DOMAIN = re.compile(rf"(?:{LABEL}\.)+[a-z]{{2,63}}", re.ASCII)
LOCAL = re.compile(r"[a-z0-9_+'-]+(?:\.[a-z0-9_+'-]+)*", re.ASCII)
MAX_AGE_DAYS = 7


def mailbox(text):
    if not isinstance(text, str) or not text.isascii() or len(text) > 254:
        return None
    local, _, domain = text.lower().partition("@")
    if len(local) <= 64 and LOCAL.fullmatch(local) and DOMAIN.fullmatch(domain):
        return local + "@" + domain
    return None


def names(row):
    aliases = row.get("aliases", [])
    if not isinstance(aliases, list):
        raise ValueError("aliases must be a list")
    keys = set()
    for label in [row.get("company"), *aliases]:
        if not isinstance(label, str):
            raise ValueError("each record needs a company")
        tokens = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", label).casefold())
        while tokens and tokens[-1] in {"inc", "llc", "ltd", "limited", "corp"}:
            tokens.pop()
        if not tokens:
            raise ValueError("invalid company name")
        keys.add("".join(tokens))
    return keys


def source_key(url, domain):
    if not isinstance(url, str) or re.search(r"[\s\\\x00-\x1f]", url):
        return None
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        if (parsed.scheme != "https" or parsed.username is not None or parsed.port not in (None, 443)
                or not DOMAIN.fullmatch(host) or not (host == domain or host.endswith("." + domain))):
            return None
    except ValueError:
        return None
    # Ignore tracking links, fragments and superficial path differences.
    path = unquote(parsed.path).casefold()
    if ".." in path.split("/"):
        return None
    return host.removeprefix("www."), "/".join(p for p in path.split("/") if p and p != ".")


def published_matches(value, address, subject):
    if not isinstance(value, str):
        return False
    if value.lower().startswith("mailto:"):
        if re.search(r"[\x00-\x1f\x7f]", unquote(value)) or "#" in value:
            return False
        path, _, query = value[7:].partition("?")
        # A plus in a mailto URI can be literal, as in a C++ vacancy.
        key, sep, content = query.partition("=")
        if query and ("&" in query or key.lower() != "subject" or not sep or unquote(content) != subject):
            return False
        value = unquote(path)
    return mailbox(value) == address


def evidence(route, today, domain, address, subject):
    if not isinstance(route, dict):
        return None, ["invalid_source"]
    key = source_key(route.get("source"), domain)
    issues = [] if key else ["check_source_domain"]
    try:
        age = (today - date.fromisoformat(route.get("checked"))).days
    except (TypeError, ValueError):
        age = -1
    if not 0 <= age <= MAX_AGE_DAYS:
        issues.append("refresh_source")
    if not published_matches(route.get("published"), address, subject):
        issues.append("check_address_or_subject")
    return key, issues


def mx_state(records):
    if not records:
        return "no_mx"
    if records == [(0, ".")]:
        return "null_mx"
    if any(not DOMAIN.fullmatch(host.lower().removesuffix(".")) for _, host in records):
        return "invalid_mx"
    return "mx"


def query_mx(domain):
    reserved = ("example", "example.com", "example.net", "example.org", "test",
                "local", "localhost", "invalid", "onion", "home.arpa", "internal")
    if any(domain == suffix or domain.endswith("." + suffix) for suffix in reserved):
        return "reserved"

    import dns.exception
    import dns.resolver

    try:
        answer = dns.resolver.resolve(domain + ".", "MX", lifetime=4, search=False)
        return mx_state([(r.preference, str(r.exchange)) for r in answer])
    except dns.resolver.NXDOMAIN:
        return "nxdomain"
    except dns.resolver.NoAnswer:
        return "no_mx"
    except dns.exception.Timeout:
        return "timeout"
    except (dns.exception.DNSException, OSError):
        return "dns_error"


def history_reason(row):
    # Dated outcomes can arrive after the original send receipt.
    events = row.get("events", [])
    if not isinstance(events, list) or any(not isinstance(e, dict) for e in events):
        raise ValueError("invalid conversation events")
    outcomes = [e.get("kind") for e in events]
    status = re.sub(r"[\s-]+", "_", str(row.get("status", "")).strip().casefold())
    flag = str(row.get("do_not_contact", "")).strip().casefold()
    delivery = str(row.get("delivery", "")).strip().casefold()
    if ("opt_out" in outcomes or flag not in {"", "false", "0", "no"}
            or status in {"opt_out", "opted_out", "do_not_contact", "unsubscribed"}):
        return "opt_out"
    if ("failed" in outcomes or status in {"bounced", "bounce", "hard_bounce", "failed"}
            or delivery in {"failed", "bounced"}):
        return "failed_route"
    if status in {"sent", "replied", "applied", "rejected", "contacted"}:
        return "prior_contact"
    if ("delayed" in outcomes or status in {"deferred", "soft_bounce", "delayed"}
            or delivery in {"deferred", "delayed"}):
        return "delivery_pending"
    return "check_history"


def assess(records, history, today, lookup=None):
    today = date.fromisoformat(today)
    old = []
    for row in history:
        if row.get("to") and row.get("email") and mailbox(row["to"]) != mailbox(row["email"]):
            raise ValueError("conflicting historical addresses")
        target = row.get("to") or row.get("email")
        if target and not mailbox(target):
            raise ValueError("invalid historical email")
        old.append((names(row), mailbox(target), history_reason(row)))
    keys = [(names(r), mailbox(r.get("to"))) for r in records]
    counts = Counter(k for company, addr in keys for k in company | {addr})
    cache = {}
    results = []
    for index, (item, (company, addr)) in enumerate(zip(records, keys), 1):
        block, hold = [], []
        for previous, target, reason in old:
            if company & previous or (addr and addr == target):
                bucket = hold if reason in {"delivery_pending", "check_history"} else block
                bucket.append(reason)
        if any(counts[k] > 1 for k in company | ({addr} if addr else set())):
            hold.append("batch_overlap")
        if item.get("invited") is not True:
            hold.append("verify_invitation")
        if item.get("warnings"):
            hold.append("review_warnings")
        subject = item.get("subject")
        if not isinstance(subject, str) or not subject.strip() or re.search(r"[\x00-\x1f\x7f]", subject):
            hold.append("check_subject")
        dns = "skipped"
        if not addr:
            hold.append("check_address")
        else:
            domain = addr.split("@")[1]
            first, issues = evidence(item, today, domain, addr, subject)
            hold.extend(issues)
            second = item.get("second")
            if second is not None:
                key, issues = evidence(second, today, domain, addr, subject)
                hold.extend(issues)
                if not key or key == first:
                    hold.append("duplicate_source")
            if not block and not hold:
                if lookup is None:
                    dns = "unchecked"
                    hold.append("dns_unchecked")
                else:
                    if domain not in cache:
                        cache[domain] = lookup(domain)
                    dns = cache[domain]
                    if dns in {"null_mx", "nxdomain"}:
                        block.append(dns)
                    elif dns != "mx":
                        hold.append(dns)
            if second is None:
                hold.append("single_source")
        results.append(dict(row=index, company=item["company"],
                            decision="block" if block else "hold" if hold else "review",
                            reasons=sorted(set(block + hold)), dns=dns, mailbox="unknown"))
    return results


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def load_rows(path, history=False):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if history and path.suffix.lower() == ".csv":
            # An unterminated quote could otherwise swallow later opt-outs.
            reader = csv.DictReader(stream, strict=True)
            header = reader.fieldnames or []
            if len(header) != len(set(header)) or not {"company", "status"} <= set(header):
                raise ValueError("history requires company and status")
            rows = list(reader)
            for row in rows:
                for key in ("company", "status", "email", "to", "delivery", "do_not_contact"):
                    value = row.get(key, "")
                    if value is None or "\n" in value or "\r" in value:
                        raise ValueError("incomplete or multiline history field")
        else:
            rows = json.load(stream, object_pairs_hook=unique_fields)
    if not isinstance(rows, list) or any(not isinstance(r, dict) or None in r for r in rows):
        raise ValueError("expected a list of records")
    return rows


def demo():
    def sample(name):
        site = name.lower() + ".example"
        addr = "careers@" + site
        return dict(company=name, to=addr, invited=True, checked="2026-01-12",
                    source="https://" + site + "/careers", published=addr, subject="Remote QA",
                    second=dict(source="https://" + site + "/team", checked="2026-01-12", published=addr))
    records = [sample("Ferry"), sample("Grove"), sample("Lake"), sample("Brook")]
    records[1].pop("second")
    old = [dict(company="Lake", status="bounced")]
    return assess(records, old, "2026-01-12", lambda d: "null_mx" if d == "brook.example" else "mx")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("routes", nargs="?", type=Path)
    parser.add_argument("--history", action="append", default=[], type=Path,
                        help="Private contact CSV or receipt JSON array. Repeat to combine.")
    parser.add_argument("--dns", action="store_true", help="Query MX records for eligible domains")
    parser.add_argument("--demo", action="store_true", help="Run a fictional offline example")
    args = parser.parse_args()
    if args.demo:
        if args.routes or args.history or args.dns:
            parser.error("use --demo alone")
        print(json.dumps(demo(), indent=2))
        return 0
    if not args.routes or not args.history:
        parser.error("provide a routes JSON file and --history, or use --demo")
    try:
        records = load_rows(args.routes)
        if not records:
            parser.error("no routes supplied")
        old = [r for path in args.history for r in load_rows(path, history=True)]
        result = assess(records, old, date.today().isoformat(), query_mx if args.dns else None)
    except ImportError:
        parser.error("--dns requires dnspython. See the skill instructions.")
    except (ValueError, OSError, csv.Error):
        parser.error("check file access, UTF-8, record structure, historical addresses and company names")
    print(json.dumps(result, indent=2))
    return int(any(r["decision"] != "review" for r in result))


if __name__ == "__main__":
    sys.exit(main())
