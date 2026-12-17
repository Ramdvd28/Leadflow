"""Unit checks for evaluation mechanics only. No model downloads required."""
import hashlib
import unittest
from pathlib import Path
from unittest.mock import patch

from compare import CRM, DRAFT, FROZEN, HEADER, compare, read_cases
from compare_report import metrics


class CompareTests(unittest.TestCase):
    def test_freeze(self):
        raw = Path(__file__).with_name(DRAFT).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), FROZEN)
        rows = read_cases(raw)
        self.assertEqual(len(rows), 38)
        self.assertEqual(len({r["case_id"] for r in rows}), 30)
        self.assertEqual(sum(r["should_invite"] == "yes" for r in rows), 12)

    def test_bad_csv(self):
        header = ",".join(HEADER)+"\n"
        for body in ("", "id,2,hello,UNKNOWN,UNKNOWN,no", "id,1,hello,,UNKNOWN,no",
                     "id,1,hello,UNKNOWN,UNKNOWN,1", "id,1,hello,null,UNKNOWN,no",
                     "id,1,hello,UNKNOWN,UNKNOWN,no\nid,1,hello,UNKNOWN,UNKNOWN,no"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                read_cases((header+body).encode())
        with self.assertRaises(ValueError):
            read_cases(b"case,turn\nx,1")

    @patch("providers.Trace.export",return_value=None)
    def test_independent_state_and_turn_counts(self, _):
        raw = (",".join(HEADER)+"\na,1,Need website,UNKNOWN,UNKNOWN,no\n"
               "a,2,INR 90000 next week,INR 90000,next week,yes\n"
               "a,3,Tuesday 3pm,INR 90000,next week,no\n"
               "b,1,hello,UNKNOWN,UNKNOWN,no\n"
               "c,1,Website INR 90000 next week,INR 90000,next week,yes\n"
               "c,2,Tuesday 3pm,INR 90000,next week,no")
        rows = compare(read_cases(raw.encode()), {"left": (CRM,None),"right": (CRM,None)})
        for arm in ("left","right"):
            self.assertEqual([r["outputs"][arm]["id"] for r in rows], [1,1,1,2,3,3])
            m=metrics(rows,arm)
            self.assertEqual((m["tp"],m["fp"],m["fn"]), (["a.2","c.1"],[],[]))
            self.assertEqual(m["booking"],["c.2"])
            self.assertEqual(m["reviews"],["a.3","b.1"])
            self.assertFalse(m["budget_errors"] or m["timeline_errors"])
            rows[1]["label"]["should_invite"]="no"
            rows[0]["label"]["should_invite"]="yes"
            m=metrics(rows,arm)
            self.assertEqual((m["fp"],m["fn"]),(["a.2"],["a.1"]))
            rows[1]["label"]["should_invite"]="yes"
            rows[0]["label"]["should_invite"]="no"
