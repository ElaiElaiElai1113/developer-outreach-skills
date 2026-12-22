"""Read-only review of first approaches and dated outcomes. No mailbox access."""
import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
import json
from pathlib import Path
import re
import unicodedata

WINDOW = 14
PROGRESS = ("interview", "proceed", "referral")
USEFUL = (*PROGRESS, "clarified")
STOP = (*USEFUL, "decline", "reply", "automatic", "failed", "delayed", "opt_out",
        "closed", "followed_up", "conflict")
DIMENSIONS = ("batch", "strategy", "route", "signal", "sample", "source_type", "grade")


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def identity(value):
    words = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value).casefold())
    while words and words[-1] in {"inc", "llc", "ltd", "limited", "corp"}:
        words.pop()
    if not words:
        raise ValueError("missing identity")
    return "".join(words)


def present(row, name):
    return isinstance(row.get(name), str) and bool(row[name].strip())


def outcome(kinds):
    for kind in (*USEFUL, "decline", "opt_out", "reply", "failed", "delayed", "automatic"):
        if kind in kinds:
            return kind
    return "no_observed_reply"


def summarize(outcomes):
    n = len(outcomes)
    counts = Counter(outcomes)
    useful = sum(counts[k] for k in USEFUL)
    progress = sum(counts[k] for k in PROGRESS)
    return dict(completed=n, outcomes=dict(counts), useful=useful, advanced=progress,
                useful_pct=round(100 * useful / n, 1) if n else None,
                advanced_pct=round(100 * progress / n, 1) if n else None)


def review(rows, today):
    if not isinstance(rows, list):
        raise ValueError("expected a list")
    names, threads, records = set(), set(), []
    groups = {field: defaultdict(list) for field in DIMENSIONS}
    current_groups = {field: defaultdict(Counter) for field in DIMENSIONS}
    failures = Counter()
    completed = []
    sent_count = 0
    for row in rows:
        record = {"company": row["company"], "decision": "hold"}
        records.append(record)
        aliases = row.get("aliases", [])
        if not isinstance(aliases, list):
            raise ValueError("expected aliases")
        labels = {identity(n) for n in [row["company"], *aliases]}
        ids = {row[k].strip() for k in ("thread", "receipt") if present(row, k)}
        if labels & names or ids & threads:
            raise ValueError("merge duplicate employer, receipt or thread")
        names.update(labels)
        threads.update(ids)
        if row.get("status") != "sent" or not all(present(row, k) for k in ("sent", "receipt", "thread")):
            record["reason"] = "missing confirmed send"
            continue
        sent = date.fromisoformat(row["sent"])
        checked = date.fromisoformat(row["checked"]) if row.get("checked") else None
        if sent > today or (checked and not sent <= checked <= today):
            raise ValueError("inconsistent observation dates")
        sent_count += 1
        events = row.get("events", [])
        if "do_not_contact" in row or "delivery" in row:
            raise ValueError("reconcile contact and delivery flags as dated events")
        if not isinstance(events, list):
            raise ValueError("expected events")
        kinds, within = set(), set()
        due, end = sent + timedelta(days=7), sent + timedelta(days=WINDOW)
        for event in events:
            day, kind = date.fromisoformat(event["date"]), event["kind"]
            if not sent <= day <= today or kind not in STOP or not present(event, "evidence"):
                raise ValueError("invalid event")
            kinds.add(kind)
            if day <= end:
                within.add(kind)
        record.update(outcome=outcome(kinds), day7=str(due), day14=str(end),
                      events=sorted(kinds), window="pending")
        if "conflict" in kinds or row.get("reconciled") is not True:
            record["outcome"] = "needs_review"
            record["reason"] = "reconcile records"
            continue
        if "failed" in kinds:
            categories = {e.get("category", "unknown") for e in events if e["kind"] == "failed"}
            if len(categories) != 1 or not categories <= {"address", "routing", "policy", "other", "unknown"}:
                raise ValueError("reconcile failure category")
            failures[categories.pop()] += 1
        for field in DIMENSIONS:
            label = row.get(field, "unknown")
            if not isinstance(label, str) or not label.strip():
                raise ValueError("bad group")
            totals = current_groups[field][label]
            totals["attempts"] += 1
            totals["failed"] += int("failed" in kinds)
            totals["pending_delay"] += int("delayed" in kinds and "failed" not in kinds)
            totals["useful"] += int(bool(kinds.intersection(USEFUL)))
            totals["automatic"] += int("automatic" in kinds)
        if not checked and not kinds:
            record["outcome"] = "unchecked"
        # Check the entire last day, even when the report is run that morning.
        if checked and checked > end:
            result = outcome(within)
            completed.append(result)
            record["window"] = result
            for field in DIMENSIONS:
                groups[field][row.get(field, "unknown")].append(result)
        if kinds:
            record.update(decision="stop", reason="review recorded events")
        elif not checked:
            record["reason"] = "check inbox coverage"
        elif today >= end:
            record.update(decision="close", reason="review outcome, no further nudge")
        elif today < due:
            record.update(decision="wait", reason="too early")
        elif checked != today or row.get("original_verified") is not True or row.get("allowed") is not True:
            record["reason"] = "recheck inbox, original and employer policy"
        elif "defer_until" in row and today < date.fromisoformat(row["defer_until"]):
            record.update(decision="wait", reason="applicant pause")
        else:
            record.update(decision="review", reason="one same-thread check-in for human review")
    return dict(as_of=str(today), sent=sent_count, pending=sent_count-len(completed),
                current=dict(Counter(r["outcome"] for r in records if "outcome" in r)),
                failure_categories=dict(failures),
                observed={field: {name: dict(totals, failed_pct=round(100 * totals["failed"] / totals["attempts"], 1))
                                  for name, totals in buckets.items()} for field, buckets in current_groups.items()},
                day14=summarize(completed),
                groups={f: {name: summarize(values) for name, values in group.items()}
                        for f, group in groups.items()}, records=records)


def example(today):
    def ago(days):
        return str(today - timedelta(days=days))
    row = dict(company="Cedar", sent=ago(18), receipt="m1", thread="t1", status="sent",
               checked=str(today), reconciled=True, strategy="one_question", route="named")
    return [dict(row, events=[dict(date=ago(14), kind="referral", evidence="response 1")]),
            dict(row, company="Vale", sent=ago(8), thread="t2", receipt="m2",
                 original_verified=True, allowed=True),
            dict(row, company="Bay", thread="t3", receipt="m3", route="shared",
                 events=[dict(date=ago(15), kind="failed", evidence="final notice")]),
            dict(company="Field", status="draft")]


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
        print(json.dumps(review(data, args.as_of), indent=2))
    except (ValueError, TypeError, KeyError, AttributeError, OSError, OverflowError):
        parser.error("Check dates, duplicate records and evidence against the review schema.")
