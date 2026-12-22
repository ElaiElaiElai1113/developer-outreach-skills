"""Exercise the same standalone tools copied into a private installation."""
from datetime import date, timedelta
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from install import install

ROOT = Path(__file__).parent / "skills"
RANK = Path("employer-discovery/scripts/shortlist.py")
REVIEW = Path("outreach-follow-up/scripts/review.py")
ranker = runpy.run_path(str(ROOT / RANK))
reporter = runpy.run_path(str(ROOT / REVIEW))
today = date(2026, 2, 18)


def ago(days):
    return (today - timedelta(days=days)).isoformat()


class Shortlist(unittest.TestCase):
    def setUp(self):
        self.data = ranker["example"](today)
        self.lead = self.data["leads"][0]

    def result(self, *rows):
        return ranker["rank"](dict(self.data, leads=list(rows)), today)

    def test_evidence_grade_and_freshness(self):
        for update in (dict(grade=None), dict(grade="B"), dict(issued=ago(31)), dict(issued=ago(-1))):
            self.assertTrue(self.result(dict(self.lead, **update))["hold"])
        result = self.result(dict(self.lead, company="A", issued=ago(16)), self.lead)
        self.assertEqual(result["research"][0]["company"], "Cedar")

    def test_graded_queue(self):
        b = dict(self.lead, company="B", issued=None, grade="B", posting_issued=ago(20),
                 manual_checked=str(today), active=True)
        a = dict(self.lead, company="A", issued=ago(60), grade="A", active=True)
        self.assertEqual([r["company"] for r in self.result(b, a, self.lead)["research"]], ["Cedar","A","B"])
        for change in (dict(manual_checked=ago(1)), dict(signal="vacancy", eligibility="pass"),
                       dict(posting_issued=ago(61)), dict(issued=ago(40))):
            self.assertTrue(self.result(dict(b, **change))["hold"])

    def test_order_and_route(self):
        a = dict(self.lead, company="A", signal="general")
        b = dict(self.lead, company="B", route="shared")
        c = dict(self.lead, company="C", signal="vacancy", eligibility="pass", route="shared")
        d = dict(self.lead, company="D", route="form")
        result = self.result(a, b, c, d, self.lead)
        self.assertEqual([r["company"] for r in result["research"]], ["C", "Cedar", "B", "A"])
        self.assertEqual(result["hold"][0]["company"], "D")

    def test_invited_person_wins_tie_only(self):
        desk = dict(self.lead, company="Birch", route="recruiting")
        founder = dict(self.lead, checked=ago(1))
        higher = dict(desk, company="Oak", signal="vacancy", eligibility="pass")
        denied = dict(founder, company="Pine", invited=False)
        groups = self.result(desk, founder, higher, denied)
        self.assertEqual([r["company"] for r in groups["research"]], ["Oak", "Cedar", "Birch"])
        self.assertEqual(groups["hold"][0]["company"], "Pine")

    def test_hard_stop_beats_fit(self):
        for change in (dict(eligibility="fail"), dict(contact="block"), dict(history="failed"),
                       dict(history="opt_out"), dict(route="prohibited")):
            self.assertTrue(self.result(dict(self.lead, **change))["exclude"])

    def test_incomplete_evidence(self):
        for change in (dict(exploratory=False), dict(checked=ago(8)), dict(checked=ago(-1)),
                       dict(invited="yes"), dict(history=None), dict(contact="hold"),
                       dict(source="file:///private"), dict(signal="news"), dict(signal="vacancy"),
                       dict(signal="general", work=[]), dict(evidence=" ")):
            self.assertTrue(self.result(dict(self.lead, **change))["hold"], change)
        other = dict(self.lead, company="River", aliases=["CEDAR, Inc."])
        self.assertEqual(len(self.result(self.lead, other)["hold"]), 2)

    def test_proof_ranking(self):
        sample = self.data["samples"][0]
        better = dict(sample, name="Portal", work=["double booking", "calendar"])
        both = dict(self.lead, work=["calendar", "double booking"])
        for bad in (dict(shareable=False), dict(link="file:///private"), dict(verification="")):
            self.data["samples"] = [dict(better, **bad), sample]
            self.assertEqual(self.result(both)["research"][0]["sample"]["name"], sample["name"])
        self.data["samples"] = [sample, better]
        self.assertEqual(self.result(both)["research"][0]["sample"]["name"], "Portal")


class Outcomes(unittest.TestCase):
    def setUp(self):
        self.row = reporter["example"](today)[1]

    def run_row(self, **fields):
        return reporter["review"]([dict(self.row, **fields)], today)

    def test_follow_up_window(self):
        for age, expected in [(6, "wait"), (7, "review"), (13, "review"), (14, "close")]:
            self.assertEqual(self.run_row(sent=ago(age))["records"][0]["decision"], expected)
        for change in (dict(status="draft"), dict(thread=""), dict(receipt=""), dict(original_verified=False),
                       dict(checked=ago(1)), dict(allowed=False), dict(reconciled=False)):
            self.assertEqual(self.run_row(**change)["records"][0]["decision"], "hold")
        self.assertEqual(self.run_row(defer_until=ago(-4))["records"][0]["decision"], "wait")
        self.assertIsNone(self.run_row()["day14"]["useful_pct"])

    def test_source_outcomes_do_not_double_count_delays(self):
        events = [dict(kind=k, date=ago(1), evidence=k) for k in ("delayed", "failed", "automatic")]
        events[1]["category"] = "address"
        report = self.run_row(events=events, source_type="vacancy", grade="A")
        self.assertEqual(report["failure_categories"], {"address": 1})
        self.assertEqual(report["observed"]["source_type"]["vacancy"],
                         dict(attempts=1, failed=1, failed_pct=100, useful=0, automatic=1, pending_delay=0))
        self.assertEqual(report["observed"]["grade"]["A"]["failed"], 1)

    def test_all_stop_events(self):
        for kind in reporter["STOP"]:
            report = self.run_row(events=[dict(kind=kind, date=ago(1), evidence="notice")])
            self.assertIn(report["records"][0]["decision"], ("stop", "hold"))

    def test_failures_and_window(self):
        rows = reporter["example"](today)
        result = reporter["review"](rows, today)
        self.assertEqual((result["sent"], result["pending"]), (3, 1))
        self.assertEqual(result["day14"]["useful_pct"], 50)
        self.assertEqual(result["groups"]["route"]["shared"]["advanced_pct"], 0)
        delayed = dict(kind="delayed", date=ago(15), evidence="delay")
        failure = dict(kind="failed", date=ago(13), evidence="final")
        out = self.run_row(sent=ago(18), events=[failure, delayed])
        self.assertEqual(out["current"], {"failed": 1})
        self.assertEqual(out["day14"]["outcomes"], {"failed": 1})

    def test_reply_progress_late_events(self):
        events = [dict(kind=k, date=ago(n), evidence="receipt") for k, n in
                  [("automatic", 18), ("clarified", 12), ("interview", 5)]]
        result = self.run_row(sent=ago(20), events=events)
        self.assertEqual(result["current"], {"interview": 1})
        self.assertEqual(result["day14"]["outcomes"], {"clarified": 1})
        events[-1]["date"] = ago(6)
        result = self.run_row(sent=ago(20), events=events)
        self.assertEqual((result["day14"]["advanced"], result["day14"]["useful"]), (1, 1))
        self.assertEqual(self.run_row(sent=ago(20), checked=ago(7))["pending"], 1)

    def test_reject_inconsistent_history(self):
        for change in (dict(do_not_contact=True), dict(delivery="failed")):
            with self.assertRaises(ValueError):
                self.run_row(**change)
        for change in (dict(sent=ago(-1)), dict(checked=ago(10)), dict(events=[dict(kind="failed", date=ago(3))]),
                       dict(events=[dict(kind="decline", date=ago(10), evidence="bad date")])):
            with self.assertRaises(ValueError):
                self.run_row(**change)
        with self.assertRaises(ValueError):
            reporter["review"]([self.row, dict(self.row, company="VALE LLC", thread="t4", receipt="m4")], today)

    def test_duplicate_fields_in_installed_inputs(self):
        with TemporaryDirectory() as tmp:
            install(Path(tmp))
            path = Path(tmp) / "input.json"
            for script, data, key, previous in [
                (RANK, ranker["example"](today), "history", '"opt_out"'),
                (REVIEW, [dict(self.row, events=[])], "events", '[{"kind":"opt_out"}]'),
            ]:
                marker = json.dumps(key) + ":"
                raw = json.dumps(data).replace(marker, marker + previous + "," + marker, 1)
                self.assertEqual(json.loads(raw), data)
                path.write_text(raw, encoding="utf8")
                cmd = [sys.executable, str(Path(tmp)/".agents"/"skills"/script)]
                failed = subprocess.run([*cmd, "--input", str(path), "--as-of", str(today)],
                                        capture_output=True, cwd=tmp)
                self.assertEqual(failed.returncode, 2)
                self.assertFalse(failed.stdout)

    def test_installed_tools(self):
        with TemporaryDirectory() as tmp:
            install(Path(tmp))
            for script in (RANK, REVIEW):
                cmd = [sys.executable, str(Path(tmp)/".agents"/"skills"/script)]
                output = subprocess.check_output([*cmd, "--demo"], cwd=tmp)
                self.assertTrue(json.loads(output))
                path = Path(tmp) / "input.json"
                path.write_text("{}", encoding="utf8")
                failed = subprocess.run([*cmd, "--input", str(path)], capture_output=True, cwd=tmp)
                self.assertEqual(failed.returncode, 2)
                self.assertNotIn(b"Traceback", failed.stderr)
