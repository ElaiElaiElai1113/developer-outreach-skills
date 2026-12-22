"""Compare local messages for editorial review. No sends, scoring or network access."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from statistics import median

URL = re.compile(r"https?://\S+", re.I)
TERMS = re.compile(r"\b(?:pay|salary|compensation|rate|rates|budget|hourly\s+range|fee|fees|wages?)\b", re.I)


def unique_fields(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("duplicate field")
    return row


def required(row, key):
    value = row[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing text")
    return value


def audit(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected messages")
    results, phrases, seen = [], Counter(), set()
    for i, row in enumerate(rows, 1):
        name = required(row, "company").strip().casefold()
        if name in seen:
            raise ValueError("repeat company")
        seen.add(name)
        subject, body = required(row, "subject"), required(row, "body")
        if "\r" in subject or "\n" in subject:
            raise ValueError("invalid subject")
        strategy = row.get("strategy", "custom")
        if strategy not in ("one_question", "terms_in_first_email", "custom"):
            raise ValueError("unknown strategy")
        links = [url.rstrip(".,;!?") for url in URL.findall(body)]
        prose = URL.sub("", body)
        words, questions = len(body.split()), prose.count("?")
        pay = bool(TERMS.search(prose))
        flags = []
        if "required_subject" in row and required(row, "required_subject") != subject:
            flags.append("restore_required_subject")
        if "proof" in row and required(row, "proof") not in links:
            flags.append("sample_link_mismatch")
        if links and row.get("links_checked") is not True:
            flags.append("verify_link_destinations")
        if row.get("product_checked") is not True:
            flags.append("check_existing_product")
        if row.get("decision_count") != 1 or type(row.get("decision_count")) is not int:
            flags.append("review_reader_decisions")
        if questions > 1:
            flags.append("multiple_questions")
        if words > 90:
            flags.append("check_for_cuts")
        if re.search(r"\bjunior\b", subject + " " + prose, re.I):
            flags.append("check_level_required")
        if (strategy == "one_question" and pay) or (strategy == "terms_in_first_email" and not pay):
            flags.append("check_trial_wording")
        if strategy == "one_question" and row.get("deferred_terms_recorded") is not True:
            flags.append("record_unresolved_terms")
        # Compare exact stretches of prose, including repeats within longer sentences.
        spans = set()
        for part in re.split(r"[.?!\n]+", prose.casefold()):
            tokens = re.findall(r"[\w’']+", part)
            spans.update(tuple(tokens[j:j+7]) for j in range(len(tokens)-6))
        phrases.update(spans)
        results.append((dict(row=i, words=words, questions=questions, links=len(links),
                             pay_language=pay, flags=flags), spans))
    for result, spans in results:
        if any(phrases[s] > 1 for s in spans):
            result["flags"].append("shared_phrase")
    return dict(messages=len(rows), median_words=median(r["words"] for r, _ in results),
                pay_mentions=sum(r["pay_language"] for r, _ in results),
                rows=[r for r, _ in results])


def example():
    return [dict(company="Cedar", subject="Booking software", strategy="one_question",
                 product_checked=True, decision_count=1, deferred_terms_recorded=True,
                 body="I built a calendar for a clinic. Would you consider remote developers in Spain?"),
            dict(company="Harbor", subject="Developer", required_subject="Open introduction",
                 strategy="one_question",
                 body="I built a calendar for a clinic. Are you hiring? What is the salary range?")]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    args = parser.parse_args()
    try:
        rows = example() if args.demo else json.loads(
            args.input.read_text("utf-8-sig"), object_pairs_hook=unique_fields)
        print(json.dumps(audit(rows), indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        parser.error("Check the private message array, required fields, duplicates and strategy.")
