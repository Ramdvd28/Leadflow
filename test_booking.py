"""Post-benchmark simulated calendar and separate safety regressions."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import providers
from flow import CRM
from mock_calendar import available


def form(event, text, buyer="maya"):
    return dict(submission=event, email=buyer+"@example.test",message=text)


HOT = "Need a website next week. Budget INR 80000."


class CalendarTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"local.db"
        self.crm = self.connection()

    def connection(self):
        crm = CRM(self.path,None)
        self.addCleanup(crm.db.close)
        return crm

    def qualify(self):
        first=self.crm.ingest(dict(mid="start",sender={"email":"maya@example.test"},
                                   text="I run a shop and need a website."))
        self.assertEqual((first["score"],first["action"]),("Warm","follow"))
        self.assertEqual(first["messages"][0].count("?"),2)
        second=self.crm.ingest(form("reply","Approved budget INR 80000. Next week."))
        self.assertEqual((second["score"],second["action"]),("Hot","invite"))
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(set(second["mock_options"]),{"SIM-A","SIM-B"})
        return second

    def test_durable_confirmation_and_replay(self):
        self.qualify()
        request=form("pick","SIM-A")
        result=self.crm.ingest(request)
        self.assertEqual(result["status"],"Confirmed")
        self.assertEqual(len(result["messages"]),3)
        self.assertIn("No real meeting",result["messages"][-1])
        self.crm.db.close()
        reopened=self.connection()
        for p,action in [(request,"replay"),(form("again","sim-a"),"duplicate"),
                         (form("alternate","book SIM-B"),"review")]:
            actual=reopened.ingest(p)
            self.assertEqual(actual["action"],action)
            self.assertEqual(actual["mock_booking"]["slot"],"SIM-A")
            self.assertEqual(actual["messages"],result["messages"])
        self.assertEqual(reopened.db.execute("SELECT count(*) FROM simulated_bookings").fetchone()[0],1)

    def test_stale_choice_and_retry(self):
        self.qualify()
        self.crm.ingest(form("other",HOT,"sam"))
        self.crm.ingest(form("other-slot","SIM-A","sam"))
        stale=self.crm.ingest(form("stale","SIM-A"))
        self.assertEqual(stale["action"],"unavailable")
        self.assertEqual(len(stale["messages"]),2)
        self.assertIsNone(stale["mock_booking"])
        self.assertEqual(list(stale["mock_options"]),["SIM-B"])
        self.assertEqual(self.crm.ingest(form("retry","SIM-B"))["action"],"confirmed")
        self.assertEqual(self.crm.ingest(form("full",HOT,"lee"))["action"],"review")

    def test_concurrent_buyers_have_one_winner(self):
        for name in ("maya","sam"):
            self.crm.ingest(form(name,HOT,name))
        def pick(name):
            c=CRM(self.path,None)
            try:
                return c.ingest(form("slot-"+name,"SIM-B",name))["action"]
            finally:
                c.db.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(pick,["maya","sam"]),["confirmed","unavailable"])
        self.assertEqual(self.crm.db.execute("SELECT count(*) FROM messages").fetchone()[0],3)

    def test_opt_out_blocks_selection_and_replay(self):
        invite=self.qualify()
        self.crm.ingest(form("stop","STOP"))
        for event in ("pick","pick","new"):
            result=self.crm.ingest(form(event,"SIM-A"))
            self.assertEqual(result["status"],"OptedOut")
            self.assertEqual(result["messages"],invite["messages"])
            self.assertIsNone(result["mock_booking"])
        self.assertEqual(len(available(self.crm.db)),2)

    def test_no_invite_no_reservation(self):
        self.assertIsNone(self.crm.ingest(form("x","SIM-B"))["mock_booking"])
        self.assertEqual(len(available(self.crm.db)),2)

    def test_failed_confirmation_does_not_claim_slot(self):
        invite=self.qualify()
        def fail(stage):
            if stage=="delivery":
                raise OSError
        self.crm.fault=fail
        result=self.crm.ingest(form("fail","SIM-B"))
        self.assertEqual(result["action"],"review")
        self.assertIsNone(result["mock_booking"])
        self.assertEqual(result["messages"],invite["messages"])

    def test_booking_write_rollback(self):
        self.qualify()
        self.crm.db.execute("""CREATE TRIGGER simulate_error BEFORE INSERT ON simulated_bookings
                               BEGIN SELECT RAISE(ABORT, 'storage failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.crm.ingest(form("pick","SIM-B"))
        self.assertEqual(self.crm.db.execute("SELECT count(*) FROM messages").fetchone()[0],2)
        self.assertEqual(len(available(self.crm.db)),2)

    @patch("urllib.request.urlopen")
    def test_live_send_disabled(self,network):
        with self.assertRaises(RuntimeError):
            providers.post("https://graph.facebook.com/v22.0/1/messages",{},"")
        network.assert_not_called()

    def test_revoked_funding(self):
        self.crm.ingest(form("x",HOT))
        revoked=self.crm.ingest(form("y","The committee rescinded our funding."))
        self.assertIsNone(revoked["fields"]["budget"])
        self.assertEqual(revoked["fields"]["timeline"],"next week")
        self.assertEqual(revoked["action"],"review")
        self.assertEqual(len(revoked["messages"]),1)

    def test_cancelled_deadline(self):
        self.crm.ingest(form("x",HOT))
        cancelled=self.crm.ingest(form("y","We are cancelling the scheduled launch."))
        self.assertIsNone(cancelled["fields"]["timeline"])
        self.assertNotIn("timeline",cancelled["evidence"])
        self.assertEqual(cancelled["action"],"review")
