import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from importlib.util import find_spec

from install import install

SCRIPT = Path("skills/contact-verification/scripts")
sys.path.insert(0, str(SCRIPT.resolve()))
import check_routes as check

DAY = "2026-01-12"
SAMPLE = dict(company="Ferry", to="join@ferry.example", source="https://ferry.example/jobs",
              published="mailto:join@ferry.example?subject=Open%20QA", subject="Open QA",
              checked=DAY, issued=DAY, invited=True, purpose="hiring", excerpt="Email your CV")
SECOND = dict(source="https://ferry.example/jobs/qa", checked=DAY, published="join@ferry.example",
              purpose="hiring", independent=True, basis="separate_posting",
              rationale="Role advert has a separate hiring owner", excerpt="Apply here for QA")


class ContactTests(unittest.TestCase):
    def test_group_guard(self):
        from datetime import datetime, timedelta
        now = datetime.fromisoformat("2026-01-15T09:00:00+08:00")
        prior = dict(company="Bay", status="sent", sent_at="2026-01-14T01:00:00+00:00", receipt="m1", reconciled=True,
                     events=[dict(kind="delayed"), dict(kind="failed")])
        checkpoint = dict(checked_at=now.isoformat(), latest="m1", inbox_clear=True,
                          sent_count=1, reviewed_failures=["m1"])
        check.group_guard(5, [prior], checkpoint, now)
        recent = dict(prior, sent_at=(now - timedelta(minutes=5)).isoformat())
        with self.assertRaises(ValueError):
            check.group_guard(1, [recent], checkpoint, now)
        check.group_guard(1, [recent], checkpoint, now, require_interval=False)
        for count, row, stamp, flag in [
            (6, recent, checkpoint, False),
            (1, recent, checkpoint, None),
            (1, recent, dict(checkpoint, latest="unknown"), False),
            (1, recent, dict(checkpoint, inbox_clear=False), False),
            (1, recent, dict(checkpoint, reviewed_failures=[]), False),
            (1, dict(recent, events=[dict(kind="delayed")]), dict(checkpoint, reviewed_failures=[]), False),
        ]:
            with self.assertRaises(ValueError):
                check.group_guard(count, [row], stamp, now, require_interval=flag)
        check.group_guard(1, [], dict(checkpoint, latest=None, sent_count=0, reviewed_failures=[]), now)
        for changes in (dict(sent_at="2026-01-14T01:00:01+00:00"), dict(reconciled=False),
                        dict(events=[dict(kind="delayed")]), dict(events=[dict(kind="conflict")])):
            with self.assertRaises(ValueError):
                check.group_guard(1, [dict(prior, **changes)], checkpoint, now)
        for changes in (dict(inbox_clear="true"), dict(latest="m2"), dict(sent_count=0),
                        dict(checked_at=(now - timedelta(minutes=16)).isoformat()), dict(reviewed_failures=[])):
            with self.assertRaises(ValueError):
                check.group_guard(1, [prior], dict(checkpoint, **changes), now)
        with self.assertRaises(ValueError):
            check.group_guard(1, [prior], checkpoint, now, history=[dict(company="Ferry", status="sent")])
        with self.assertRaises(ValueError):
            check.group_guard(1, [dict(prior, events=[])], dict(checkpoint, reviewed_failures=[]),
                              now, history=[dict(company="Bay", status="bounced")])
        for opts in (dict(limit=4), dict(hours=25), dict(hours=0)):
            with self.assertRaises(ValueError):
                check.group_guard(5, [prior], checkpoint, now, **opts)

    def test_history_can_override_an_older_sent_log(self):
        from datetime import datetime
        now = datetime.fromisoformat("2026-01-15T09:00:00+08:00")
        prior = dict(company="Bay", status="sent", sent_at="2026-01-14T01:00:00+00:00",
                     receipt="m1", reconciled=True, events=[])
        checkpoint = dict(checked_at=now.isoformat(), latest="m1", inbox_clear=True,
                          sent_count=1, reviewed_failures=[])
        for extra in [dict(delivery="Delayed"), dict(events=[dict(kind="delayed")]),
                      dict(events=[dict(kind="conflict")]), dict(delivery="failed"),
                      dict(mid="m2"), dict(company="Other"), dict(reconciled=False)]:
            with self.assertRaises(ValueError):
                check.group_guard(1, [prior], checkpoint, now, history=[dict(prior, **extra)])
        prior["events"] = [dict(kind="failed")]
        checkpoint["reviewed_failures"] = ["m1"]
        warning = dict(company="Bay", mid="m1", status="sent", delivery="deferred")
        check.group_guard(1, [prior], checkpoint, now, history=[warning])
        for extra in [dict(mid=None), dict(mid="m2"), dict(company="Ship"),
                      dict(events=[dict(kind="conflict")])]:
            with self.assertRaises(ValueError):
                check.group_guard(1, [prior], checkpoint, now, history=[dict(warning, **extra)])

    def test_reconciled_outcomes(self):
        prior = dict(company="Ferry", status="sent", events=[dict(kind="delayed")])
        self.assertEqual(check.history_reason(prior), "prior_contact")
        prior["events"].append(dict(kind="failed"))
        self.assertEqual(check.history_reason(prior), "failed_route")
        prior["events"].append(dict(kind="opt_out"))
        self.assertEqual(check.history_reason(prior), "opt_out")
        with self.assertRaises(ValueError):
            check.history_reason(dict(prior, events="unstructured"))

    def test_mailto_plus_is_literal(self):
        link = "mailto:join@ferry.example?subject=C++"
        self.assertTrue(check.published_matches(link, SAMPLE["to"], "C++"))
        self.assertFalse(check.published_matches(link, SAMPLE["to"], "C  "))

    def test_ambiguous_records_fail_closed(self):
        with self.assertRaises(ValueError):
            self.one(history=[dict(company="Other", status="sent", to="a@b.example", email=SAMPLE["to"])])
        with TemporaryDirectory() as tmp:
            bad = Path(tmp) / "duplicate.csv"
            bad.write_text("company,status,company\nFerry,sent,Other\n")
            with self.assertRaises(ValueError):
                check.load_rows(bad, history=True)

    @unittest.skipUnless(find_spec("dns"), "optional dnspython adapter")
    @patch("dns.resolver.resolve")
    def test_domain_only_lookup(self, resolve):
        import dns.resolver
        for domain in ("ferry.example", "example.com", "a.local"):
            self.assertEqual(check.query_mx(domain), "reserved")
        resolve.assert_not_called()
        answer = [Mock(address="8.8.8.8")]
        addresses = Mock(canonical_name="mx.testmail.", __iter__=lambda self: iter(answer))
        resolve.side_effect = [[Mock(preference=10, exchange="mx.testmail.")], addresses]
        self.assertEqual(check.query_mx("unit.testmail"), "mx")
        self.assertEqual([call.args for call in resolve.call_args_list],
                         [("unit.testmail.", "MX"), ("mx.testmail.", "A")])
        self.assertTrue(all(call.kwargs == dict(lifetime=4, search=False) for call in resolve.call_args_list))
        for failure, state in [(dns.resolver.NXDOMAIN, "nxdomain"), (dns.resolver.NoAnswer, "no_mx"),
                               (dns.exception.Timeout, "timeout"), (OSError, "dns_error")]:
            resolve.side_effect = failure
            self.assertEqual(check.query_mx("unit.testmail"), state)

    def one(self, *, history=(), records=None, lookup=None, **changes):
        return check.assess(records or [dict(SAMPLE, **changes)], history, DAY, lookup)[0]

    def test_no_evidence_is_never_clearance(self):
        self.assertIn("dns_unchecked", self.one()["reasons"])
        self.assertEqual(self.one(lookup=lambda d: "mx")["decision"], "hold")
        self.assertEqual(self.one(second=SECOND, lookup=lambda d: "mx")["decision"], "review")
        self.assertEqual(self.one(second=SECOND, lookup=lambda d: "mx")["mailbox"], "unknown")

    def test_evidence_and_instructions_before_dns(self):
        for change in [
            dict(checked="2025-12-31"), dict(checked="2026-01-13"), dict(invited="yes"),
            dict(invited=False), dict(warnings=["placeholder contact"]), dict(subject="QA"),
            dict(source="https://ferry.example@other.example/a"), dict(to="join@ferrx.example"),
            dict(published="mailto:join@ferry.example?cc=other@ferry.example"),
            dict(published="mailto:join@ferry.example?subject=Open%20QA&subject=x"),
            dict(published="mailto:join@ferry.example%0D%0ABcc:x@x.example"),
            dict(to="join..a@ferry.example"), dict(to="a@bad-.example"), dict(to="a@localhost"),
            dict(to="x@ferry.example,join@ferry.example"), dict(to="x@127.0.0.1"),
            dict(published="join@ferry.example", source="https://third.example/jobs")]:
            spy = Mock(return_value="mx")
            with self.subTest(change=change):
                self.assertNotEqual(self.one(second=SECOND, lookup=spy, **change)["decision"], "review")
                spy.assert_not_called()

    def test_repeated_or_conflicting_sources(self):
        for extra in [dict(source=SAMPLE["source"]+"/?utm=1#jobs"),
                      dict(source="https://www.ferry.example/jobs"), dict(checked="2020-01-01"),
                      dict(published="other@ferry.example"), dict(source="https://bad.example/team")]:
            row = self.one(second=dict(SECOND, **extra), lookup=lambda d: "mx")
            self.assertEqual(row["decision"], "hold")

    def test_history_and_suppression_precede_network(self):
        for event, expected in [
            (dict(company="Ferry LLC", status="sent"), "block"),
            (dict(company="Other", to="JOIN@FERRY.EXAMPLE", status="bounced"), "block"),
            (dict(company="Other", to=SAMPLE["to"], status="sent", delivery="failed"), "block"),
            (dict(company="Ferry", status="sent", do_not_contact="YES"), "block"),
            (dict(company="Ferry", status="opted_out"), "block"),
            (dict(company="Ferry", status="deferred"), "hold"),
            (dict(company="Ferry", status="draft"), "hold"),
            (dict(company="Harbor", status="replied"), "block")]:
            spy = Mock(return_value="mx")
            self.assertEqual(self.one(history=[event], aliases=["Harbor"], lookup=spy)["decision"], expected)
            spy.assert_not_called()

    def test_batch_conflicts_are_symmetric(self):
        for other in [dict(company="Ferry Ltd.", to="other@ferry.example"),
                      dict(company="Ship", aliases=["Ferry"]), dict(company="Other")]:
            rows = check.assess([SAMPLE, dict(SAMPLE, **other)], [], DAY)
            self.assertTrue(all("batch_overlap" in r["reasons"] for r in rows))

    def test_dns_distinctions_and_cache(self):
        for state in ["no_mx", "timeout", "dns_error", "null_mx", "nxdomain", "invalid_mx"]:
            found = self.one(second=SECOND, lookup=lambda d: state)
            self.assertEqual(found["decision"], "block" if state in ("null_mx","nxdomain") else "hold")
        self.assertEqual(check.mx_state([(0, ".")]), "null_mx")
        self.assertEqual(check.mx_state([(0, "."),(5,"mx.example.")]), "invalid_mx")
        self.assertEqual(check.mx_state([]), "no_mx")
        self.assertEqual(check.mx_state([(10,"mail.ferry.example.")]), "mx")
        lookup = Mock(return_value="mx")
        check.assess([SAMPLE], [], DAY, lookup)
        lookup.assert_called_once_with("ferry.example")

    def test_context_is_required_even_with_two_matching_pages(self):
        for extra in [dict(purpose="privacy"), dict(independent="yes"),
                      dict(excerpt="Email YOUR cv!"), dict(excerpt=" "), dict(purpose="footer")]:
            spy = Mock()
            result = self.one(second=dict(SECOND, **extra), lookup=spy)
            self.assertEqual(result["decision"], "hold")
            spy.assert_not_called()
        for issued, decision in [("2025-12-13", "review"), ("2025-12-12", "hold"),
                                 ("2026-01-13", "hold"), ("today", "hold")]:
            result = self.one(issued=issued, second=dict(SECOND, purpose="contact"), lookup=lambda d: "mx")
            self.assertEqual(result["decision"], decision)
        self.assertEqual(self.one(issued=DAY, second=dict(SECOND, purpose="privacy"),
                                  lookup=lambda d: "mx")["decision"], "hold")
        self.assertEqual(self.one(purpose=None, second=SECOND, lookup=lambda d: "mx")["decision"], "hold")

    def test_extended_window(self):
        for issued, active, grade in [("2025-12-13", True, "A+"), ("2025-12-12", True, "A"),
                                      ("2025-11-13", True, "A"), ("2025-11-12", True, "C"),
                                      ("2025-11-13", False, "C")]:
            row = self.one(issued=issued, active=active, second=SECOND, lookup=lambda _: "mx")
            self.assertEqual(row["grade"], grade)
        self.assertEqual(self.one(active=False, second=SECOND, lookup=lambda _: "mx")["decision"], "hold")

    def test_independent_posting_is_for_manual_introductions_only(self):
        second = dict(SECOND, active=True, issued="2025-11-13", role="QA engineer")
        review = dict(checked=DAY, rationale="Confirmed active role and open invitation on original pages")
        route = dict(issued=None, active=True, introduction=True, second=second)
        def run(**changes):
            return self.one(lookup=lambda _: "mx", **dict(route, **changes))
        self.assertEqual(run()["grade"], "B")
        self.assertEqual(run()["decision"], "hold")
        self.assertEqual(run(manual=review)["decision"], "review")
        self.assertNotIn("watch_receipt", run(watch_digest="b"*64))
        for extra in (dict(issued="2025-11-12"), dict(issued="2026-01-13"), dict(issued=""),
                      dict(issued="20260112"), dict(role=""), dict(active=False), dict(basis="separate_team"),
                      dict(purpose="contact"), dict(published="other@ferry.example"), dict(source=SAMPLE["source"])):
            self.assertNotEqual(run(second=dict(second, **extra), manual=review)["decision"], "review")
        for changes in (dict(issued="2020-01-01"), dict(issued="junk"), dict(introduction=False),
                        dict(active=False), dict(checked="2026-01-11"), dict(warnings=["no AI"])):
            self.assertEqual(run(manual=review, **changes)["decision"], "hold")
        self.assertEqual(run(manual=dict(review, checked="2026-01-11"))["decision"], "hold")
        self.assertEqual(run(manual=review, history=[dict(company="Ferry",status="bounced")])["grade"], "D")

    def test_role_subject_and_separate_final_group(self):
        second = dict(SECOND, active=True, issued=DAY, role="QA engineer",
                      published="mailto:join@ferry.example?subject=QA%20role", role_subject="QA role")
        review = dict(checked=DAY, rationale="Confirmed hiring on both employer pages")
        intro = dict(SAMPLE, issued=None, active=True, introduction=True, second=second, manual=review)
        other = json.loads(json.dumps(dict(SAMPLE, second=SECOND)).replace("Ferry", "Other").replace("ferry.example", "other.example"))
        def assess(rows):
            return check.assess(rows, [], DAY, lambda _: "mx", final=rows)
        self.assertEqual(assess([intro])[0]["decision"], "review")
        self.assertEqual(assess([other])[0]["decision"], "review")
        with self.assertRaisesRegex(ValueError, "separately"):
            assess([other, intro])
        second["role_subject"] = "Something else"
        self.assertEqual(assess([intro])[0]["decision"], "hold")

    def test_undated_without_a_dated_posting_never_reaches_review(self):
        for prefix, purpose in [("careers", "contact"), ("work", "hiring")]:
            address = prefix + "@ferry.example"
            row = dict(SAMPLE, to=address, published=address,
                       second=dict(SECOND, purpose=purpose, published=address))
            del row["issued"]
            result = self.one(records=[row], lookup=lambda _: "mx")
            self.assertEqual((result["grade"], result["decision"]), ("C", "hold"))
            self.assertIn("missing_issue_date", result["reasons"])
        for issued in ["2025-12-12", "2026-01-13", "20260112", None]:
            self.assertEqual(self.one(issued=issued, second=SECOND, lookup=lambda _: "mx")["decision"], "hold")
        self.assertEqual(self.one(issued="2025-12-13", second=SECOND, lookup=lambda _: "mx")["grade"], "A+")
        self.assertEqual(self.one(issued=None, active=True, second=SECOND)["grade"], "C")
        self.assertEqual(self.one(issued=None, second=SECOND, history=[dict(company="Ferry", status="bounced")])["grade"], "D")
        self.assertEqual(self.one(checked="2026-01-11", second=SECOND)["decision"], "hold")

    def test_independence_basis_and_watch(self):
        for extra in [dict(basis="shared_template"), dict(rationale=" "), dict(rationale=None),
                      dict(excerpt="Email your CV to us"), dict(basis=None)]:
            spy = Mock()
            result = self.one(second=dict(SECOND, **extra), lookup=spy)
            self.assertEqual(result["decision"], "hold")
            spy.assert_not_called()
        digest = "a" * 64
        result = self.one(second=SECOND, watch_digest=digest, lookup=lambda _: "mx")
        self.assertEqual(result["watch_receipt"]["outreach"]["to"], SAMPLE["to"])
        self.assertEqual(result["watch_receipt"]["digest"], digest)
        self.assertNotIn("watch_receipt", self.one(second=SECOND, watch_digest=digest, issued=None))
        self.assertNotIn("watch_receipt", self.one(second=SECOND, watch_digest=digest, checked="2026-01-11",
                                                   issued="2026-01-10", lookup=lambda _: "mx"))

    def test_final_recheck(self):
        row = dict(SAMPLE, second=SECOND)
        for changes in (dict(to="other@ferry.example"), dict(company="Other"), dict(subject="Open"),
                        dict(bcc="other@ferry.example"), dict(cC="other@ferry.example"),
                        {" BCc ": ["other@ferry.example"]}, dict(To="other@ferry.example"),
                        {"SUBJECT ": "Different"}, dict(Company="Another")):
            spy = Mock()
            with self.assertRaises(ValueError):
                check.assess([row], [], DAY, spy, final=[dict(row, **changes)])
            spy.assert_not_called()
        with self.assertRaises(ValueError):
            check.assess([row], [], DAY, final=[])
        self.assertEqual(check.assess([row], [], DAY, lambda d: "mx", final=[row])[0]["decision"], "review")
        old = dict(row, second=dict(SECOND, checked="2026-01-11"))
        self.assertIn("refresh_before_send", check.assess([old], [], DAY, final=[row])[0]["reasons"])

    def test_different_identity_same_domain_requires_review(self):
        other = dict(company="Other", to="foo@ferry.example", status="bounced")
        spy = Mock()
        self.assertIn("domain_history", self.one(history=[other], second=SECOND, lookup=spy)["reasons"])
        both = check.assess([SAMPLE, dict(SAMPLE, **other)], [], DAY, spy)
        self.assertTrue(all("batch_domain_overlap" in row["reasons"] for row in both))
        spy.assert_not_called()

    @unittest.skipUnless(find_spec("dns"), "optional dnspython adapter")
    @patch("dns.resolver.resolve")
    def test_mail_targets(self, resolve):
        import dns.resolver
        mx = [Mock(preference=p, exchange=h) for p, h in [(0,"a.testmail."),(5,"b.testmail.")]]
        def answer(host, ip):
            return Mock(canonical_name=host, __iter__=lambda self: iter([Mock(address=ip)]))
        v6 = answer("a.testmail.", "2001:4860:4860::8888")
        v4 = answer("b.testmail.", "8.8.8.8")
        resolve.side_effect = [mx, dns.resolver.NoAnswer, v6, v4]
        self.assertEqual(check.query_mx("unit.testmail"), "mx")
        resolve.side_effect = [mx, v6, dns.exception.Timeout, dns.resolver.NoAnswer]
        self.assertEqual(check.query_mx("unit.testmail"), "partial_mx")
        resolve.side_effect = [mx, answer("a.testmail.", "127.0.0.1"), dns.resolver.NoAnswer, v4]
        self.assertEqual(check.query_mx("unit.testmail"), "primary_unresolved")
        resolve.side_effect = [mx, v4, v4]  # CNAME on primary
        self.assertEqual(check.query_mx("unit.testmail"), "primary_unresolved")
        resolve.side_effect = [[Mock(preference=1, exchange="a.local.")]]
        self.assertEqual(check.query_mx("unit.testmail"), "primary_unresolved")
        for state in ("primary_unresolved", "partial_mx", "review_mx_set"):
            self.assertEqual(self.one(second=SECOND, lookup=lambda d: state)["decision"], "hold")

    def test_installed_cli_offline_and_redaction(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            install(base)
            cli = base/".agents"/SCRIPT/"check_routes.py"
            f=base/"in.json"
            h=base/"log.csv"
            f.write_text(json.dumps([SAMPLE]))
            h.write_text("company,status,do_not_contact\nFerry,bounced,\n")
            run = lambda *opts: subprocess.run([sys.executable, str(cli), str(f), *opts],
                                                capture_output=True, text=True)
            result=run("--history",str(h))
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)[0]["decision"], "block")
            self.assertNotIn(SAMPLE["to"], result.stdout)
            self.assertNotIn(SAMPLE["source"], result.stdout)
            for bad in ['Other,"sent\nFerry,opt_out\n', 'Other,"sent\nFerry,opt_out"\n', "Ferry\n"]:
                h.write_text("company,status\n" + bad)
                malformed = run("--history", str(h))
                self.assertEqual(malformed.returncode, 2)
                self.assertEqual(malformed.stdout, "")
            self.assertEqual(run().returncode, 2)
            h.write_text("unrelated,data\nother,row\n")
            self.assertEqual(run("--history",str(h)).returncode,2)
            demo=subprocess.run([sys.executable,str(cli),"--demo"], capture_output=True,text=True)
            self.assertEqual(demo.returncode,0)
            self.assertEqual({r["decision"] for r in json.loads(demo.stdout)},{"review","block","hold"})
