"""Review public job-inquiry routes against private history. Never sends mail."""
import argparse
from collections import Counter
import csv
from datetime import date, datetime, timedelta
import ipaddress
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


def age_days(page, today):
    try:
        issued = date.fromisoformat(page.get("issued"))
        if str(issued) == page["issued"] and issued <= date.fromisoformat(page["checked"]):
            return (today - issued).days
    except (KeyError, TypeError, ValueError):
        pass
    return -1


def documented(value):
    return isinstance(value, str) and bool(value.strip())


def corroborated_intro(item, today):
    other = item.get("second")
    return (item.get("issued") is None and item.get("active") is True
            and item.get("introduction") is True and isinstance(other, dict)
            and other.get("purpose") == "hiring" and other.get("active") is True
            and other.get("basis") == "separate_posting" and documented(other.get("role"))
            and 0 <= age_days(other, today) <= 60)


def evidence_strength(item, today, final):
    """Evaluate recorded context, never infer intent from a URL or local part."""
    other = item.get("second")
    pages = [item] + ([other] if isinstance(other, dict) else [])
    reasons = []
    if final and any(p.get("checked") != today.isoformat() for p in pages):
        reasons.append("refresh_before_send")
    if item.get("purpose") != "hiring":
        reasons.append("confirm_hiring_use")
    age = age_days(item, today)
    if item.get("active", True) is not True or (age > 30 and item.get("active") is not True):
        reasons.append("recheck_open_status")
    if corroborated_intro(item, today):
        manual = item.get("manual")
        if (not isinstance(manual, dict) or manual.get("checked") != str(today)
                or not documented(manual.get("rationale"))
                or any(page.get("checked") != str(today) for page in pages)):
            reasons.append("manual_review_required")
    elif item.get("issued") is None:
        reasons.append("missing_issue_date")
    elif age < 0:
        reasons.append("invalid_issue_date")
    elif age > 60:
        reasons.append("stale_invitation")
    if isinstance(other, dict) and ("issued" in other and not 0 <= age_days(other, today) <= 60
                                   or other.get("active", True) is not True):
        reasons.append("recheck_corroboration")
    excerpts = []
    for page in pages:
        context = page.get("excerpt")
        words = re.findall(r"\w+", unicodedata.normalize("NFKC", context).casefold()) if isinstance(context, str) else []
        if not words:
            reasons.append("missing_context")
        excerpts.append(" ".join(words))
    if other is None:
        return "single", reasons
    if not isinstance(other, dict):
        return "unconfirmed", reasons + ["confirm_independence"]
    note = other.get("rationale")
    if (other.get("independent") is not True
            or other.get("basis") not in ("separate_posting", "separate_team", "separate_channel")
            or not isinstance(note, str) or not note.strip()
            or any(" " + a + " " in " " + b + " " for a, b in (excerpts, excerpts[::-1]))):
        return "unconfirmed", reasons + ["confirm_independence"]
    if other.get("purpose") == "hiring":
        return "dated_posting" if corroborated_intro(item, today) else "two_hiring", reasons
    if other.get("purpose") == "contact" and not reasons:
        return "recent_hiring", reasons
    return "unconfirmed", reasons + ["weak_corroboration"]


def mx_state(records):
    if not records:
        return "no_mx"
    if records == [(0, ".")]:
        return "null_mx"
    if any(not DOMAIN.fullmatch(host.lower().removesuffix(".")) for _, host in records):
        return "invalid_mx"
    return "mx"


def reserved_domain(domain):
    reserved = ("example", "example.com", "example.net", "example.org", "test",
                "local", "localhost", "invalid", "onion", "home.arpa", "internal")
    return any(domain == suffix or domain.endswith("." + suffix) for suffix in reserved)


def public_target(host):
    import dns.exception
    import dns.resolver

    if reserved_domain(host):
        return False
    for kind in ("A", "AAAA"):
        try:
            answer = dns.resolver.resolve(host + ".", kind, lifetime=4, search=False)
            if str(answer.canonical_name).lower().rstrip(".") != host:
                return False
            for record in answer:
                ip = ipaddress.ip_address(record.address)
                if ip.is_global and not ip.is_multicast:
                    return True
        except dns.resolver.NXDOMAIN:
            return False
        except (dns.exception.DNSException, OSError, ValueError):
            continue
    return False


def query_mx(domain):
    if reserved_domain(domain):
        return "reserved"

    import dns.exception
    import dns.resolver

    try:
        answer = dns.resolver.resolve(domain + ".", "MX", lifetime=4, search=False)
        records = [(r.preference, str(r.exchange).lower()) for r in answer]
        state = mx_state(records)
        if state != "mx":
            return state
        if len(records) > 12:
            return "review_mx_set"
        priority = min(p for p, _ in records)
        resolved = {host: public_target(host.removesuffix(".")) for host in sorted({h for _, h in records})}
        if not any(resolved[h] for p, h in records if p == priority):
            return "primary_unresolved"
        return "mx" if all(resolved.values()) else "partial_mx"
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


def check_headers(row):
    required = {"company", "to", "subject"}
    for key, value in row.items():
        normalized = key.strip().casefold()
        if normalized in required and key != normalized:
            raise ValueError("ambiguous message fields")
        if normalized in {"cc", "bcc"} and value not in (None, "", []):
            raise ValueError("extra recipients require review")


def assess(records, history, today, lookup=None, *, final=None):
    if final is not None:
        if not final or len(final) != len(records):
            raise ValueError("one final message required per route")
        for route, draft in zip(records, final):
            check_headers(route)
            check_headers(draft)
            if any(draft.get(k) != route.get(k) for k in ("company", "to", "subject")):
                raise ValueError("reconcile final recipients and subjects before DNS")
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
    domains = Counter(addr.split("@")[1] for _, addr in keys if addr)
    cache = {}
    results = []
    for index, (item, (company, addr)) in enumerate(zip(records, keys), 1):
        block, hold = [], []
        for previous, target, reason in old:
            if company & previous or (addr and addr == target):
                bucket = hold if reason in {"delivery_pending", "check_history"} else block
                bucket.append(reason)
            elif addr and target and addr.split("@")[1] == target.split("@")[1]:
                hold.append("domain_history")
        if any(counts[k] > 1 for k in company | ({addr} if addr else set())):
            hold.append("batch_overlap")
        if item.get("invited") is not True:
            hold.append("verify_invitation")
        if not isinstance(item.get("warnings", []), list) or item.get("warnings"):
            hold.append("review_warnings")
        subject = item.get("subject")
        if not isinstance(subject, str) or not subject.strip() or re.search(r"[\x00-\x1f\x7f]", subject):
            hold.append("check_subject")
        dns = "skipped"
        support, issues = evidence_strength(item, today, final is not None)
        hold.extend(issues)
        if not addr:
            hold.append("check_address")
        else:
            domain = addr.split("@")[1]
            if domains[domain] > 1:
                hold.append("batch_domain_overlap")
            first, issues = evidence(item, today, domain, addr, subject)
            hold.extend(issues)
            second = item.get("second")
            if second is not None:
                # A supporting vacancy can prescribe a subject only for its own role.
                second_subject = subject
                if support == "dated_posting" and documented(second.get("role_subject")):
                    second_subject = second["role_subject"]
                key, issues = evidence(second, today, domain, addr, second_subject)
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
        if block:
            grade = "D"
        elif set(hold) - {"manual_review_required"}:
            grade = "C"
        elif support == "dated_posting":
            grade = "B"
        else:
            grade = "A+" if age_days(item, today) <= 30 else "A"
        results.append(dict(row=index, company=item["company"], grade=grade,
                            decision="block" if block else "hold" if hold else "review",
                            reasons=sorted(set(block + hold)), dns=dns, support=support, mailbox="unknown"))
        if not hold and not block and (receipt := watch_receipt(item, today, grade)):
            results[-1]["watch_receipt"] = receipt
    if final is not None and any(r["grade"] == "B" for r in results) and any(r["grade"] != "B" for r in results):
        raise ValueError("Review grade B introductions separately.")
    return results


def watch_receipt(item, today, grade):
    """Optional private handoff for today's independently checked Company Watch route."""
    digest = item.get("watch_digest")
    if (not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest)
            or any(p["checked"] != str(today) for p in (item, item["second"]))):
        return None
    details = {k: item[k] for k in ("company", "source", "to", "subject")}
    if grade == "B":
        details.update(posting_issued=item["second"]["issued"], manual_checked=str(today),
                       role=item["second"]["role"], active=True)
    else:
        details.update(issued=item["issued"], active=True)
    details.update(second=item["second"]["source"], grade=grade, mailbox="unknown",
                   basis=item["second"]["basis"], dns="mx")
    return dict(digest=digest, checker="outreach-v2", checked=str(today),
                verdict="pass", reference="Local route review " + digest[:12], outreach=details)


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
        return dict(company=name, to=addr, invited=True, checked="2026-01-12", issued="2026-01-05",
                    source="https://" + site + "/careers", published=addr, subject="Remote QA",
                    purpose="hiring", excerpt="Send open applications here",
                    second=dict(source="https://" + site + "/jobs/qa", checked="2026-01-12",
                                purpose="hiring", excerpt="Apply for QA by email", independent=True,
                                basis="separate_team", rationale="Recruiting team maintains its own directory",
                                published=addr))
    records = [sample(n) for n in ("Ferry", "Grove", "Lake", "Brook", "Dune")]
    records[-1]["second"].update(purpose="privacy", excerpt="Privacy requests")
    records[1].pop("second")
    old = [dict(company="Lake", status="bounced")]
    return assess(records, old, "2026-01-12", lambda d: "null_mx" if d == "brook.example" else "mx")


def group_guard(count, log, checkpoint, now, limit=5, hours=24, history=(), *, require_interval=True):
    """Check an operator's recent inbox review against the entire sent log."""
    if (type(require_interval) is not bool or type(limit) is not int or limit < 1 or type(hours) is not int or hours < 1
            or not 1 <= count <= limit):
        raise ValueError("Check group size or observation interval.")
    verified = datetime.fromisoformat(checkpoint["checked_at"])
    if (verified.utcoffset() is None or now.utcoffset() is None
            or not timedelta() <= now - verified <= timedelta(minutes=15)
            or checkpoint.get("inbox_clear") is not True):
        raise ValueError("Refresh and reconcile inbox, spam, drafts and notices.")
    failed, seen, logged, suppressed = set(), {}, set(), set()
    latest = None
    for row in log:
        key = row["receipt"]
        sent = datetime.fromisoformat(row["sent_at"])
        if (row.get("status") != "sent" or row.get("reconciled") is not True
                or not isinstance(key, str) or not key.strip() or key in seen
                or sent.utcoffset() is None or sent > verified or not isinstance(row["events"], list)):
            raise ValueError("Reconcile every send before proceeding.")
        seen[key] = names(row)
        logged.update(seen[key])
        latest = max(latest or (sent, key), (sent, key))
        events = {event["kind"] for event in row["events"]}
        if (events - {"interview", "proceed", "referral", "clarified", "decline", "reply", "automatic",
                      "failed", "delayed", "opt_out", "closed", "followed_up", "conflict"}
                or (history_reason(row) == "failed_route" and "failed" not in events)
                or str(row.get("delivery")).strip().casefold() in ("delayed", "deferred", "pending", "conflict")):
            raise ValueError("Reconcile all delivery evidence as dated events.")
        if "conflict" in events or ("delayed" in events and "failed" not in events):
            raise ValueError("Resolve pending notices or conflicts.")
        if "failed" in events:
            failed.add(key)
            suppressed.update(names(row))
    for previous in history:
        identities = names(previous)
        ids = {previous[k] for k in ("mid", "receipt") if previous.get(k)}
        receipt = next(iter(ids), None)
        status = str(previous.get("status", "")).strip().casefold()
        delivery = str(previous.get("delivery", "")).strip().casefold()
        states = {status, delivery} | {event["kind"] for event in previous.get("events", [])}
        if ("conflict" in states or previous.get("reconciled") is False or len(ids) > 1
                or (receipt and not identities & seen.get(receipt, set()))):
            raise ValueError("Resolve conflicting or missing send records.")
        # A sent status suppresses repeat contact but can conceal a later delay.
        if states & {"delayed", "deferred", "pending", "soft_bounce"} and receipt not in failed:
            raise ValueError("Resolve outstanding delivery notices against the exact receipt.")
        if states & {"failed", "bounced", "bounce", "hard_bounce"}:
            if (receipt and receipt not in failed) or not identities & suppressed:
                raise ValueError("Reconcile the failure against its original send.")
        if status == "sent" and not identities & logged:
            raise ValueError("Restore missing sends in the complete log.")
    if require_interval and latest and now - latest[0] < timedelta(hours=hours):
        raise ValueError("Wait for the observation interval after the last send.")
    if (checkpoint["latest"] != (latest[1] if latest else None)
            or type(checkpoint["sent_count"]) is not int or checkpoint["sent_count"] != len(seen)
            or not isinstance(checkpoint["reviewed_failures"], list)
            or sorted(failed) != sorted(checkpoint["reviewed_failures"])):
        raise ValueError("Recheck send count, last receipt and every failure before continuing.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("routes", nargs="?", type=Path)
    parser.add_argument("--history", action="append", default=[], type=Path,
                        help="Private contact CSV or receipt JSON array. Repeat to combine.")
    parser.add_argument("--dns", action="store_true", help="Check MX records and public target addresses")
    parser.add_argument("--final", type=Path, help="Require fresh sources and match final messages in order")
    parser.add_argument("--log", type=Path, help="Complete sent log for final review")
    parser.add_argument("--checkpoint", type=Path, help="Fresh inbox reconciliation JSON object")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--demo", action="store_true", help="Run an offline example")
    args = parser.parse_args()
    if args.demo:
        if args.routes or args.history or args.dns or args.final or args.log or args.checkpoint:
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
        final = load_rows(args.final) if args.final else None
        if args.final:
            if not args.log or not args.checkpoint:
                parser.error("--final requires --log and --checkpoint")
            log = load_rows(args.log)
            checkpoint = json.loads(args.checkpoint.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
            group_guard(len(records), log, checkpoint, datetime.now().astimezone(), args.limit, args.hours, old)
            old.extend(log)
        elif args.log or args.checkpoint:
            parser.error("--log and --checkpoint require --final")
        result = assess(records, old, date.today().isoformat(), query_mx if args.dns else None, final=final)
    except ImportError:
        parser.error("--dns requires dnspython. See the skill instructions.")
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, OSError, csv.Error):
        parser.error("check evidence, group interval, inbox checkpoint, log, history and final message fields")
    print(json.dumps(result, indent=2))
    return int(any(r["decision"] != "review" for r in result))


if __name__ == "__main__":
    sys.exit(main())
