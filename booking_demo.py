"""Repeat the simulated booking without a browser, model, or external calls."""
import json
import os
from flow import CRM


def walkthrough():
    os.environ.pop("LANGFUSE_PUBLIC_KEY", None)
    db = CRM(":memory:", None)
    email = "mira@example.test"
    first = dict(mid="dm1", sender={"email":email}, text="We need a website.")
    answer = dict(submission="form2", email=email,
                  message="The agency quoted ₹40k, but our approved budget is ₹90k. Next week.")
    choice = dict(submission="form3", email=email, message="SIM-A")
    turns = [first,answer,choice,choice,dict(choice,submission="again"),
             dict(choice,submission="stop",message="STOP"),
             dict(choice,submission="suppressed",message="SIM-B")]
    try:
        for payload in turns:
            lead = db.ingest(payload)
            yield {k: lead[k] for k in ("id","score","action","status")} | {
                "message_count":len(lead["messages"]),
                "mock_slot":(lead["mock_booking"] or {}).get("slot")}
    finally:
        db.db.close()


if __name__ == "__main__":
    for row in walkthrough():
        print(json.dumps(row))
