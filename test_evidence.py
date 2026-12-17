"""Synthetic Phase 1 regressions. No model server or network required."""
import json
import unittest

from evidence import resolve_terms
from extract import candidates
from flow import CRM


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.crm = CRM(":memory:", None)
        self.addCleanup(self.crm.db.close)
        self.event = 0

    def submit(self, message):
        self.event += 1
        return self.crm.ingest(dict(submission=str(self.event), email="buyer@example.test",
                                    message=message))

    def test_approved_beats_quote_in_either_order(self):
        for message in (
            "The last agency quoted ₹80k, but our approved budget is ₹40k.",
            "Our approved budget is ₹40k. The last agency quoted ₹80k.",
        ):
            with self.subTest(message=message):
                term = resolve_terms(message)["budget"]
                self.assertEqual(term.value, "₹40k")
                self.assertEqual(term.evidence.lower(), "our approved budget is ₹40k")
                self.assertIn(term.evidence, message)

    def test_no_invite_on_vendor_price(self):
        lead = self.submit("Need a website next week. The last agency quoted ₹80k, "
                           "but our approved budget is ₹40k.")
        self.assertEqual((lead["score"], lead["action"]), ("Warm", "follow"))
        self.assertEqual(lead["fields"]["budget"], "₹40k")
        self.assertEqual(lead["evidence"]["budget"]["evidence"], "our approved budget is ₹40k")
        self.assertNotIn("₹40k", json.dumps(lead["history"], ensure_ascii=False))

    def test_quote_alone_is_not_funding(self):
        lead = self.submit("Website next week. Agency quoted ₹80k.")
        self.assertIsNone(lead["fields"]["budget"])
        self.assertEqual((lead["action"], lead["messages"]), ("review", []))

    def test_uncertain_alternative_does_not_leave_a_false_winner(self):
        self.assertIsNone(resolve_terms("Next week, or maybe next month")["timeline"].value)
        self.assertIsNone(resolve_terms("Budget ₹80,000 to 100,000")["budget"].value)
        self.assertIsNone(resolve_terms("Budget ₹80k pending approval")["budget"].value)

    def test_repeated_value_is_not_a_conflict(self):
        term = resolve_terms("Rs. 80,000 quoted and Rs. 40,000 approved. Rs. 40,000 approved.")["budget"]
        self.assertEqual((term.value, term.evidence), ("Rs. 40,000", "Rs. 40,000 approved"))

    def test_omitted_field_keeps_earlier_evidence(self):
        first = self.submit("Need a website. Budget ₹80k.")
        reply = self.submit("Next week")
        self.assertEqual(reply["evidence"]["budget"], first["evidence"]["budget"])
        self.assertEqual(reply["action"], "invite")

    def test_conflicting_amounts_cannot_be_selected_by_model(self):
        def model(prompt, message, schema):
            self.assertEqual(schema["properties"]["budget"]["enum"], [None])
            return json.dumps(candidates(message))
        self.crm.model = model
        lead = self.submit("Website next week. Budget ₹80k or ₹90k.")
        self.assertEqual(lead["reason"], "unresolved budget")
        self.assertEqual(lead["action"], "review")
        self.assertEqual(lead["history"][-1]["retries"], [])

    def test_multiple_deadlines_are_unknown(self):
        for dates in ("next week or next month", "12 June or 20 June",
                      "2027-03-01 or 2027-03-12", "March 2, 2027 or March 4, 2027"):
            with self.subTest(dates=dates):
                term = resolve_terms("Need a website for ₹90k by " + dates)["timeline"]
                self.assertEqual((term.value, term.evidence, term.status), (None, None, "unresolved"))

    def test_delivery_date_distinct_from_kickoff(self):
        term = resolve_terms("Kickoff 4 July. Delivery by 22 July.")["timeline"]
        self.assertEqual((term.value, term.evidence), ("22 July", "Delivery by 22 July"))

    def test_timeline_conflict_blocks_invitation(self):
        lead = self.submit("CRM for ₹80k next week or next month")
        self.assertIsNone(lead["fields"]["timeline"])
        self.assertEqual((lead["action"],lead["messages"]), ("review", []))

    def test_hinglish(self):
        lead = self.submit("Website agle hafte chahiye. ₹90k ka quote tha, lekin ₹40k approved hai.")
        self.assertEqual(lead["fields"]["timeline"], "agle hafte")
        self.assertEqual(lead["evidence"]["budget"]["evidence"], "₹40k approved hai")
        self.assertEqual(lead["score"], "Warm")

    def test_explicit_later_correction(self):
        self.submit("Need a website. Budget ₹80k.")
        lead = self.submit("Correction: budget changed from ₹80k to ₹40k. Next week.")
        self.assertEqual(lead["fields"]["budget"], "₹40k")
        self.assertEqual(lead["fields"]["timeline"], "Next week")
        self.assertEqual(lead["action"], "follow")
        self.assertNotIn("Google Meet", " ".join(lead["messages"]))

    def test_later_date_correction(self):
        self.submit("Need a website next month.")
        lead = self.submit("Revised deadline next week. Approved budget ₹80k.")
        self.assertEqual(lead["fields"]["timeline"], "next week")
        self.assertEqual(lead["evidence"]["timeline"]["evidence"], "Revised deadline next week")
        self.assertEqual(lead["action"], "invite")

    def test_unclear_reply_invalidates_older_amount(self):
        self.submit("Website. Budget ₹80k.")
        lead = self.submit("Budget ₹60k or ₹90k. Next week.")
        self.assertIsNone(lead["fields"]["budget"])
        self.assertNotIn("budget",lead["evidence"])
        self.assertEqual(lead["action"], "review")
        self.assertEqual(len(lead["messages"]), 1)

    def test_unsupported_change_is_not_authoritative(self):
        self.submit("Website for ₹80k.")
        lead = self.submit("₹90k next week")
        self.assertIsNone(lead["fields"]["budget"])
        self.assertEqual(lead["action"], "review")

    def test_withdrawn_deadline_cannot_survive(self):
        self.submit("Website next week")
        lead = self.submit("Deadline postponed. Budget ₹95k.")
        self.assertIsNone(lead["fields"]["timeline"])
        self.assertEqual(lead["action"], "review")

    def test_slot_does_not_replace_project_deadline(self):
        first = self.submit("Website next week for ₹90k.")
        reply = self.submit("Tuesday 3pm IST")
        self.assertEqual(first["evidence"],reply["evidence"])
        self.assertEqual(reply["action"], "booking")

    def test_withdrawal_and_call_in_same_reply(self):
        first = self.submit("Need a website. Approved budget ₹90k. Urgent deadline.")
        self.assertEqual(first["action"], "invite")
        reply = self.submit("Budget is no longer approved. Tuesday at 3 works for a call.")
        self.assertIsNone(reply["fields"]["budget"])
        self.assertNotIn("budget", reply["evidence"])
        self.assertEqual(reply["fields"]["timeline"], "Urgent")
        self.assertEqual(reply["evidence"]["timeline"], first["evidence"]["timeline"])
        self.assertEqual(reply["action"], "review")
        self.assertIsNone(reply["preference"])
        self.assertEqual(reply["messages"], first["messages"])

    def test_separate_deadline_change_survives_slot_filter(self):
        terms = resolve_terms("Revised deadline next month. Tuesday at 3 works for a call.",
                              awaiting_slot=True)
        self.assertEqual(terms["timeline"].value, "next month")

    def test_opt_out_clears_supporting_phrases(self):
        self.submit("Website next month for ₹80k.")
        self.assertEqual(self.submit("STOP")["evidence"], {})
