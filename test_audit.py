import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from install import install

SCRIPT = Path("skills/outreach-review/scripts/audit.py")
module = runpy.run_path(str(Path(__file__).parent / SCRIPT))
audit = module["audit"]


class DraftAudit(unittest.TestCase):
    def setUp(self):
        self.first, self.second = module["example"]()

    def flags(self, **values):
        return audit([dict(self.first, **values)])["rows"][0]["flags"]

    def test_trial_and_repeat(self):
        result = audit([self.first, self.second])
        self.assertEqual(result["pay_mentions"], 1)
        a, b = result["rows"]
        self.assertEqual(a["flags"], ["shared_phrase"])
        self.assertIn("shared_phrase", b["flags"])
        for flag in ("restore_required_subject", "review_reader_decisions", "multiple_questions",
                     "check_trial_wording", "record_unresolved_terms", "check_existing_product"):
            self.assertIn(flag, b["flags"])
        self.assertIn("check_trial_wording", self.flags(strategy="terms_in_first_email"))
        self.assertIn("review_reader_decisions", self.flags(decision_count=True))
        self.assertIn("review_reader_decisions", self.flags(decision_count=2))

    def test_hourly_range_is_a_pay_request(self):
        self.assertIn("check_trial_wording", self.flags(body="What hourly range do you offer?"))
        self.assertNotIn("check_trial_wording", self.flags(body="How do you handle hourly imports?"))

    def test_links_and_language(self):
        link = "https://sample.example/pay?view=work"
        data = dict(body="Would you consider me?\n" + link, proof=link)
        self.assertEqual(self.flags(**data), ["verify_link_destinations"])
        self.assertEqual(self.flags(**data, links_checked=True), [])
        self.assertIn("sample_link_mismatch", self.flags(**dict(data, proof=link[:-1])))
        self.assertIn("check_for_cuts", self.flags(body="test " * 91))
        self.assertIn("check_level_required", self.flags(subject="Junior Developer"))

    def test_invalid_records(self):
        for bad in ([], [None], [self.first, self.first], [dict(self.first, strategy=None)],
                    [dict(self.first, body=" ")], [dict(self.first, subject="one\ntwo")]):
            with self.assertRaises((ValueError, TypeError)):
                audit(bad)

    def test_installed_private_cli(self):
        with TemporaryDirectory() as tmp:
            install(Path(tmp))
            cmd = [sys.executable, str(Path(tmp) / ".agents" / SCRIPT)]
            report = subprocess.check_output([*cmd, "--demo"], cwd=tmp)
            self.assertEqual(json.loads(report), audit(module["example"]()))
            self.assertNotIn(b"Cedar", report)
            self.assertNotIn(b"clinic", report)
            source = Path(tmp) / "input.json"
            raw = json.dumps([self.first]).replace('"body":', '"body":"confidential","body":')
            source.write_text(raw, encoding="utf8")
            failed = subprocess.run([*cmd, "--input", str(source)], cwd=tmp, capture_output=True)
            self.assertEqual(failed.returncode, 2)
            self.assertFalse(failed.stdout)
            self.assertNotIn(b"confidential", failed.stderr)
            self.assertEqual(source.read_text("utf8"), raw)
