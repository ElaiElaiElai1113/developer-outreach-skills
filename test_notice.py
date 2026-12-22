import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path("skills/contact-verification/scripts").resolve()))
from check_notice import compare


SENT = b"Message-ID: <one@sender.example>\nTo: Team <jobs@ferry.example>\n\n"
REPORT = b"""Content-Type: multipart/report; report-type=delivery-status; boundary=report

--report
Content-Type: text/plain

Human-readable text is not authoritative.
--report
Content-Type: message/delivery-status

Reporting-MTA: dns; mx.sender.example

Final-Recipient: rfc822; jobs@ferry.example
Action: failed
Status: 4.4.1

--report
Content-Type: text/rfc822-headers

Message-ID: <one@sender.example>
To: jobs@ferry.example

--report--
"""


class NoticeTests(unittest.TestCase):
    def test_final_action_and_delay(self):
        result = compare(SENT, REPORT)
        self.assertEqual(result, dict(action="failed", status="4.4.1", category="routing", decision="block", mailbox="unknown"))
        self.assertEqual(compare(SENT, REPORT.replace(b"failed", b"delayed"))["decision"], "hold")
        for code in (b"5.1.1", b"5.7.1", b"5.1.3"):
            msg = REPORT.replace(b"4.4.1", code).replace(b"text/rfc822-headers", b"message/rfc822")
            self.assertEqual(compare(SENT, msg)["decision"], "block")
            self.assertEqual(compare(SENT, msg)["category"], "policy" if code == b"5.7.1" else "address")

    def test_global_headers(self):
        notice = REPORT.replace(b"text/rfc822-headers", b"message/global-headers")
        self.assertEqual(compare(SENT, notice)["decision"], "block")
        encoded = notice.replace(b"message/global-headers",
                                 b"message/global-headers\nContent-Transfer-Encoding: quoted-printable")
        encoded = encoded.replace(b"one@sender.", b"one=3D@send=\ner.")
        self.assertEqual(compare(SENT.replace(b"one@", b"one=@"), encoded)["decision"], "block")

    def test_returned_headers_and_integrity(self):
        line = b"To: jobs@ferry.example\n"
        self.assertEqual(compare(SENT, REPORT.replace(line, b""))["decision"], "block")
        for change in (b"To: another@ferry.example\n", line + line,
                       b"Cc: another@ferry.example\n", line + b"Bcc: another@ferry.example\n"):
            with self.assertRaises(ValueError):
                compare(SENT, REPORT.replace(line, change))
        with self.assertRaises(ValueError):
            compare(SENT, REPORT.split(b"--report--")[0])

    def test_ambiguous_or_unrelated(self):
        for before, after in [(b"one@", b"two@"), (b"jobs@", b"info@"), (b"failed", b"delivered"),
                              (b"Status:", b"Status: 5.1.1\nStatus:"),
                              (b"Status:", b"Original-Recipient: rfc822; other@ferry.example\nStatus:"),
                              (b"Status:", b"\nFinal-Recipient: rfc822; other@ferry.example\nStatus:"),
                              (b"4.4.1", b"2.0.0"), (b"multipart/report", b"multipart/mixed")]:
            with self.subTest(after=after), self.assertRaises(ValueError):
                compare(SENT, REPORT.replace(before, after))
        with self.assertRaises(ValueError):
            compare(SENT.replace(b"Team", b"more@ferry.example, Team"), REPORT)
