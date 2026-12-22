"""Rank reviewed research leads offline. Never infer an invitation from an update."""
import argparse
from collections import Counter
from datetime import date, timedelta
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def key(value):
    if not isinstance(value, str):
        raise ValueError("expected a name")
    words = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value).casefold())
    while words and words[-1] in {"inc", "llc", "ltd", "limited", "corp"}:
        words.pop()
    if not words:
        raise ValueError("empty name")
    return "".join(words)


def public_link(value):
    if not isinstance(value, str):
        return False
    if any(c.isspace() or ord(c) < 32 for c in value):
        return False
    url = urlsplit(value)
    return url.scheme == "https" and bool(url.hostname) and url.username is None


def tags(values):
    if not isinstance(values, list):
        raise ValueError("expected tags")
    return {key(v) for v in values}


def match(work, samples):
    choices = []
    needs = tags(work)
    for sample in samples:
        if sample.get("shareable") is not True or not public_link(sample.get("link")):
            continue
        if not all(isinstance(sample.get(k), str) and sample[k].strip()
                   for k in ("name", "proof", "verification")):
            continue
        common = needs & tags(sample["work"])
        if common:
            choices.append((len(common), sample["name"], sample["link"], sorted(common)))
    if choices:
        count, name, link, common = min(choices, key=lambda x: (-x[0], x[1], x[2]))
        return {"name": name, "link": link, "matched": common, "overlap": count}
    return None


def rank(data, today):
    leads, samples = data["leads"], data["samples"]
    if not isinstance(leads, list) or not isinstance(samples, list):
        raise ValueError("expected lists")
    keys = [{key(row["company"])} | tags(row.get("aliases", [])) for row in leads]
    counts = Counter(name for group in keys for name in group)
    result = {"research": [], "hold": [], "exclude": []}
    for row, names in zip(leads, keys):
        record = {"company": row["company"]}
        signal = row.get("signal")
        route = row.get("route")
        gate = row.get("eligibility")
        reasons = []
        if row.get("history") in ("contacted", "failed", "opt_out", "excluded"):
            reasons.append("previous contact or exclusion")
        if gate == "fail" or route == "prohibited" or row.get("contact") == "block":
            reasons.append("hard stop")
        if reasons:
            result["exclude"].append(dict(record, reasons=reasons))
            continue
        if row.get("history") != "clear" or any(counts[k] > 1 for k in names):
            reasons.append("reconcile history or alias")
        evidence = row.get("evidence")
        if not public_link(row.get("source")) or not isinstance(evidence, str) or not evidence.strip():
            reasons.append("check official invitation")
        if not row.get("checked") or not 0 <= (today - date.fromisoformat(row["checked"])).days <= 7:
            reasons.append("recheck date")
        grade = row.get("grade")
        field = "posting_issued" if grade == "B" else "issued"
        try:
            issued = date.fromisoformat(row.get(field))
            age = (today - issued).days
            current = str(issued) == row[field] and issued <= date.fromisoformat(row["checked"])
        except (KeyError, TypeError, ValueError):
            current, age = False, -1
        allowed = (grade == "A+" and 0 <= age <= 30
                   or grade == "A" and 0 <= age <= 60 and (age <= 30 or row.get("active") is True)
                   or grade == "B" and signal in ("team", "general") and row.get("issued") is None
                   and row.get("active") is True and row.get("checked") == row.get("manual_checked") == str(today)
                   and 0 <= age <= 60)
        if not current or not allowed or row.get("active", True) is not True:
            reasons.append("resolve evidence grade, scope and dates")
        if signal not in ("vacancy", "team", "general"):
            reasons.append("no hiring invitation")
        if route == "form":
            reasons.append("use designated form")
        elif route not in ("named", "recruiting", "shared") or row.get("contact") != "review":
            reasons.append("resolve contact checks")
        if row.get("invited") is not True:
            reasons.append("verify route permission")
        if gate != "pass" and not (gate == "terms_unknown" and signal in ("team", "general")
                                   and row.get("exploratory") is True):
            reasons.append("check eligibility")
        if reasons:
            result["hold"].append(dict(record, reasons=reasons))
            continue
        sample = match(row["work"], samples)
        if not sample:
            result["hold"].append(dict(record, reasons=["verify relevant sample or review proof manually"]))
            continue
        factors = {"hiring": {"vacancy": 6, "team": 3, "general": 0}[signal],
                   "terms": int(gate == "pass"),
                   "route": int(route in ("named", "recruiting"))}
        result["research"].append(dict(record, score=sum(factors.values()), factors=factors,
                                       signal=signal, grade=grade, issued=row.get("issued"),
                                       posting_issued=row.get("posting_issued") if grade == "B" else None, route=route, sample=sample, checked=row["checked"],
                                       source=row["source"], eligibility=gate))
    result["research"].sort(key=lambda r: (("A+", "A", "B").index(r["grade"]), -r["score"],
                                          -date.fromisoformat(r["issued"] or r["posting_issued"]).toordinal(),
                                          -r["sample"]["overlap"],
                                          r["route"] != "named",
                                          -date.fromisoformat(r["checked"]).toordinal(), r["company"]))
    return result


def example(today):
    lead = dict(company="Cedar", source="https://cedar.example/jobs", checked=today.isoformat(),
                grade="A+", issued=(today - timedelta(days=2)).isoformat(),
                evidence="The booking team invites introductions", signal="team",
                history="clear", route="named", invited=True, contact="review",
                eligibility="terms_unknown", exploratory=True, work=["double booking"])
    return dict(leads=[lead, dict(lead, company="Vale", source="https://vale.example/jobs",
                                  evidence="Apply online only", route="form")],
                samples=[dict(name="Court calendar", link="https://sample.example/calendar",
                              proof="Added a reservation constraint", verification="Two simultaneous requests",
                              work=["double booking"], shareable=True)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--demo", action="store_true")
    inputs.add_argument("--input", type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    try:
        data = example(args.as_of) if args.demo else json.loads(
            args.input.read_text("utf-8-sig"), object_pairs_hook=unique_fields)
        print(json.dumps(rank(data, args.as_of), indent=2))
    except (ValueError, TypeError, KeyError, AttributeError, OSError):
        parser.error("Check the private input against the shortlist schema.")
