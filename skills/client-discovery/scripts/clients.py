"""Offline review of public observations. No network calls, mailing or contact approval."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit

TARGETS = dict(Buyer=10, Agency=8, Problem=5, Referral=4, General=3)
FIELDS = {"company", "source", "url", "need", "lane", "published", "referrer",
          "aliases", "budget", "deadline", "fit", "request"}
RULES = [
    ("Agency", r"subcontract|overflow (work|support)|white.label partner|freelance partners"),
    ("Buyer", r"(?=.*(?:looking for|need (?:a|help|someone)|seeking|hiring|wanted))"
              r"(?=.*(?:develop|freelanc|automat|integrat|software|webhook|shopify|test|crm|bug|contractor|engineer|saas))"),
    ("Problem", r"manual (entry|process)|manually|duplicate (bookings|orders)|broken checkout|repetitive task"),
]


def text(value, limit=900):
    if not isinstance(value, str) or not value.strip() or len(value.encode("utf-16-le")) > 2*limit:
        raise ValueError("Check missing or oversized fields")
    if any(unicodedata.category(c) in ("Cf", "Cc") for c in value):
        raise ValueError("Remove control characters")
    return value.strip()


def words(s):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", s).casefold())


def identities(row):
    result = set()
    aliases = row.get("aliases", [])
    if not isinstance(aliases, list):
        raise ValueError("Check aliases")
    for name in [row.get("company"), *aliases]:
        tokens = words(text(name))
        while tokens and tokens[-1] in {"inc", "llc", "ltd", "limited", "corp"}:
            tokens.pop()
        if not tokens:
            raise ValueError("Missing identity")
        result.add("".join(tokens))
    return result


def extract(row):
    if not isinstance(row, dict):
        raise ValueError("Expected object")
    if row.get("format") == "company-watch/1":
        if row.get("demo") or row.get("review") != "saved":
            raise ValueError("Only private saved updates")
        e = row["entry"]
        if not isinstance(e, dict):
            raise ValueError("Check feed fields")
        return dict(company=row["company"], source="Feed", url=e["url"],
                    need=" ".join((e["title"]+" "+e.get("summary","")).split())[:900],
                    published=e.get("published") or "")
    if row.keys()-FIELDS:
        raise ValueError("Unexpected fields")
    return dict(row)


def prepare(row, now, samples):
    row = extract(row)
    ids = identities(row)
    row.pop("aliases", None)
    for key in ("company","source","need","url"):
        text(row[key], {"company":120,"source":120,"url":2048}.get(key,900))
    data = {k: text(v,2048 if k=="url" else 900) for k,v in row.items() if v!=""}
    u = urlsplit(data["url"])
    if (u.scheme!="https" or not re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}",u.hostname or "")
            or u.username is not None or u.port is not None or re.search(r"[\s\\]",data["url"])
            or u.hostname.endswith((".local",".internal",".localhost"))):
        raise ValueError("Check public HTTPS source")
    url = u._replace(netloc=u.hostname,fragment="").geturl()
    need = data["need"]
    if re.search(r"\bunpaid\b|equity.only|no budget|volunteer|for hire|not hiring",need,re.I):
        raise ValueError("Negative or seller signal")
    lane = data.get("lane") or next((k for k,v in RULES if re.search(v,need,re.I)),None)
    if lane not in TARGETS or (lane=="Referral" and not data.get("referrer")):
        raise ValueError("Check category and relationship")
    data["lane"] = lane
    age = float("inf")
    if "published" in data:
        stamp = data["published"]
        if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)",stamp):
            raise ValueError("Provide a timestamp and zone")
        issued = datetime.fromisoformat(stamp.replace("Z","+00:00"))
        age = (now-issued).total_seconds()/3600
        if age < 0:
            raise ValueError("Future date")
        data["published"] = issued.astimezone(timezone.utc).isoformat().replace("+00:00","Z")
    score = 20 if age<=24 else 15 if age<=72 else 5 if age<=168 else 0
    score += {"Unknown":0,"Paid project":35,"Specific need":20}[data.get("request","Unknown")]
    score += sum(points for k,points in [("fit",20),("budget",15),("deadline",10)] if data.get(k))
    haystack = " "+" ".join(words(need))+" "
    matches = [(sum(" "+" ".join(words(t))+" " in haystack for t in s["work"]),s["name"])
               for s in samples if s.get("shareable") is True]
    count, sample = max(matches, default=(0,""))
    if count:
        data["sample"] = text(sample)
    return (-score, age), ids, url, data


def scan(rows, history, now, samples=()):
    if not isinstance(rows,list) or not isinstance(history,list):
        raise ValueError("Provide arrays")
    seen, urls = set(), set()
    for row in history:
        seen.update(identities(row))
    candidates, held, items = [], [], []
    for index, row in enumerate(rows,1):
        try:
            order, ids, url, data = prepare(row,now,samples)
            candidates.append((order,index,ids,url,data))
        except (ValueError,KeyError,TypeError,OverflowError):
            held.append(dict(row=index,reason="Check identity, signal, fields, URL or date"))
    # Propagate aliases across this candidate set before choosing the highest ranked row.
    groups = {}
    for _,_,ids,_,_ in candidates:
        group = ids.union(*(groups.get(i,set()) for i in ids))
        for name in group:
            groups[name] = group
    remaining = TARGETS.copy()
    for order,index,ids,url,data in sorted(candidates):
        group = groups[next(iter(ids))]
        if seen & group or url in urls:
            held.append(dict(row=index,reason="History or duplicate"))
        elif len(items)>=200:
            held.append(dict(row=index,reason="Preview limit"))
        else:
            seen.update(group)
            urls.add(url)
            items.append(data)
            remaining[data["lane"]] = max(0,remaining[data["lane"]]-1)
    return dict(format="client-research/1", items=items, held=held,
                shortfall=remaining, status="Research only. Check all routes and prior contact.")


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate JSON fields")
    return dict(pairs)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations",type=Path)
    parser.add_argument("--history",type=Path,required=True)
    parser.add_argument("--samples",type=Path)
    params = parser.parse_args()

    def load(path):
        return json.loads(path.read_text(encoding="utf-8-sig"),object_pairs_hook=unique)

    try:
        print(json.dumps(scan(load(params.observations),load(params.history),datetime.now(timezone.utc),
                              load(params.samples) if params.samples else []),indent=2))
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
        parser.error(str(exc))
