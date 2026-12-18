"""Prepare a private, read-only research queue from Company Watch export(s)."""
import argparse
import csv
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit


def key(value):
    name = unicodedata.normalize("NFKC", value).casefold()
    words = re.findall(r"[^\W_]+", name)
    while words and words[-1] in {"inc", "llc", "ltd", "limited", "corp"}:
        words.pop()
    return "".join(words)


def history(paths):
    names = set()
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            if path.suffix.lower() == ".csv":
                reader = csv.DictReader(stream)
                if not {"company", "employer"}.intersection(reader.fieldnames or []):
                    raise ValueError("Expected company or employer column")
                rows = list(reader)
            else:
                obj = json.load(stream)
                if isinstance(obj, dict) and "jobs" in obj:
                    rows = obj["jobs"] + obj.get("excluded", []) + obj.get("events", [])
                elif isinstance(obj, list):
                    rows = obj
                else:
                    raise ValueError("Expected an application history or list of records")
            for row in rows:
                name = row.get("company") or row.get("employer")
                if isinstance(name, str) and key(name):
                    names.add(key(name))
    return names


def work_sample(match):
    def note(key):
        value = match.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else None

    return {"name": match["name"], "proof": note("proof"), "verification": note("verification")}


def queue(records, prior, *, evidence=False):
    grouped = {}
    for r in records:
        if r.get("format") != "company-watch/1":
            raise ValueError("Expected company-watch/1 export")
        if r.get("demo") or r.get("review") != "saved":
            continue
        entry = r["entry"]
        url = urlsplit(entry["url"])
        if url.scheme not in ("https", "http") or not url.hostname or url.username is not None:
            raise ValueError("Invalid article URL")
        name = key(r["company"])
        if not name:
            raise ValueError("Missing company")
        group = grouped.setdefault(name, {
            "company": r["company"],
            "history": "possible overlap" if name in prior else "manual check required",
            "status": "research only",
            "checks": ["verify original", "check aliases and prior conversations",
                       "confirm hiring, geography and compensation", "verify contact policy"],
            "updates": {},
        })
        update = {
            "title": entry["title"], "url": entry["url"], "published": entry.get("published"),
            "matches": [m["name"] for m in r["matches"]]
        }
        if evidence:
            update["evidence"] = [work_sample(m) for m in r["matches"]]
        group["updates"][r["id"]] = update
    return list(grouped.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", nargs="+", type=Path)
    parser.add_argument("--history", type=Path, action="append", default=[])
    parser.add_argument("--evidence", action="store_true",
                        help="Include private project contributions and checks in the local output")
    args = parser.parse_args()
    items = []
    for path in args.exports:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        items.extend(data if isinstance(data, list) else [data])
    print(json.dumps(queue(items, history(args.history), evidence=args.evidence), indent=2))
