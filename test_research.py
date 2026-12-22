import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from install import install
from research import history, queue


class Tests(unittest.TestCase):
    def setUp(self):
        self.r = dict(format="company-watch/1", review="saved", company="Orbit, Ltd.",
                      entry=dict(title="Hello", url="https://example.org/blog"),
                      id="a", matches=[dict(name="Booking")])

    def test_history_and_dedup(self):
        with TemporaryDirectory() as tmp:
            f = Path(tmp) / "history.csv"
            f.write_text("company,status\nOrbit,sent\n")
            h = Path(tmp) / "applications.json"
            h.write_text('{"jobs":[],"excluded":[{"employer":"Sample"}]}')
            names = history([f, h])
            self.assertIn("sample", names)
            result = queue([self.r, self.r, dict(self.r, id="b", company="Orbit")], names)
            self.assertEqual(len(result), 1)
            self.assertEqual(len(result[0]["updates"]), 2)
            self.assertEqual(result[0]["history"], "possible overlap")

    def test_no_clearance(self):
        self.assertEqual(queue([dict(self.r, demo=True), dict(self.r, review="inbox")], set()), [])
        self.assertEqual(queue([dict(self.r, hiring="yes")], set())[0]["status"], "research only")
        with self.assertRaises(ValueError):
            queue([dict(self.r, entry=dict(url="javascript:alert(1)"))], set())

    def test_optional_evidence_stays_private_by_default(self):
        work = dict(name="Calendar", proof="Added a calendar", verification="Local test",
                    link="https://example.org", notes="private")
        row = dict(self.r, matches=[work, dict(name="Legacy")])
        plain = queue([row], set())[0]["updates"]["a"]
        self.assertEqual(plain["matches"], ["Calendar", "Legacy"])
        self.assertNotIn("evidence", plain)
        enriched = queue([row], set(), evidence=True)[0]
        self.assertEqual(enriched["status"], "research only")
        self.assertEqual(enriched["updates"]["a"]["evidence"], [
            {"name": "Calendar", "proof": "Added a calendar", "verification": "Local test"},
            {"name": "Legacy", "proof": None, "verification": None},
        ])
        self.assertEqual(queue([dict(row, demo=True)], set(), evidence=True), [])

    def test_install(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            self.assertEqual(install(path), 14)
            for skill in (path / ".agents/skills").iterdir():
                doc = (skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("name: " + skill.name + "\n", doc)
                self.assertIn("$" + skill.name, (skill / "agents/openai.yaml").read_text())
            with self.assertRaises(SystemExit):
                install(path)
