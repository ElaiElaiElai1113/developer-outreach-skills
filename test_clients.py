import sys
import unittest
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, str(Path(__file__).parent/'skills/client-discovery/scripts'))
NOW = datetime(2026, 1, 2, tzinfo=timezone.utc)
RAW = dict(company="East", need="Looking for a freelance developer to fix a booking bug",
           url="https://east.example/project", source="Community", published="2026-01-01T00:00:00Z")


class ClientTest(unittest.TestCase):
    def test_install_and_scan(self):
        from clients import scan
        rows = [RAW, dict(RAW, company="East LLC", url=RAW['url']+"2"),
                dict(RAW, company="West", url="https://west.example", need="Seeking agency subcontractors")]
        result = scan(rows, [], NOW, [dict(name="Scheduler",work=["booking"],shareable=True)])
        self.assertEqual(result["format"], "client-research/1")
        self.assertEqual([r["lane"] for r in result["items"]], ["Buyer","Agency"])
        self.assertEqual(result["items"][0]["sample"], "Scheduler")
        self.assertEqual(result["shortfall"]["Buyer"],9)
        self.assertEqual(len(result["held"]), 1)
        self.assertFalse(scan(rows, [dict(company="East",aliases=["West"])], NOW)["items"])

    def test_fail_closed(self):
        from clients import scan
        for change in (dict(url="javascript:alert(1)"),dict(published="2026-01-03T00:00:00Z"),
                       dict(need="Looking for an unpaid developer"),dict(paid="20"),dict(lane="Referral")):
            self.assertFalse(scan([dict(RAW,**change)],[],NOW)["items"])
        record = dict(format="company-watch/1",review="saved",company="East",entry=dict(title=RAW["need"],summary="",url=RAW["url"],published=RAW["published"]))
        self.assertEqual(len(scan([record],[],NOW)["items"]),1)
        self.assertFalse(scan([dict(record,demo=True)],[],NOW)["items"])

    def test_rank_conditions_and_alias_chain(self):
        from clients import scan
        data = [dict(RAW,company="West",url="https://west.example",published="2026-01-01T22:00:00Z"),
                dict(RAW,request="Paid project",budget="USD 500",deadline="Friday",fit="Previous fix"),
                dict(RAW,lane="Referral",company="Partner",referrer="Worked together",url="https://partner.example",published="")]
        out = scan(data,[],NOW)
        self.assertEqual([x["company"] for x in out["items"]], ["East","West","Partner"])
        self.assertEqual(out["shortfall"]["Referral"],3)
        self.assertFalse(scan([dict(RAW,aliases=["Mid"]),dict(data[0],aliases=["Mid"])],
                              [{"company":"West"}],NOW)["items"])
