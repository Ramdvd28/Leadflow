# Local booking release verification

This section covers changes made after [Phase 2](Phase2.md). The previous reports and challenge labels remain frozen. These are synthetic regression tests of defined behaviors. They do not estimate accuracy on unseen leads.

## Reproduce

From a clean clone in a Python 3.11 virtual environment run the following.

```sh
pip install -r requirements.txt
python -m unittest -q
python -m unittest test_booking -v
python booking_demo.py
```

The full suite contains 56 tests. Ten in test_booking.py cover the new release. The walkthrough below runs with rules and an empty in-memory database. The durability and contention tests use temporary on-disk SQLite files and independent connections.

|Incoming event|CRM result|Cumulative messages|
|---|---|---:|
|Instagram website enquiry|Warm, followed|1|
|Website reply with approved ₹90k and next week|Hot, invited|2|
|SIM-A|Hot, confirmed in simulation|3|
|Same event ID|Replay|3|
|Same text under another ID|Duplicate|3|
|STOP|Opted out|3|
|SIM-B after opt-out|Suppressed|3|

## What the checks establish

- The same email carries qualification between two sources. One code reserves one fictional slot for one lead. A fresh connection sees the same confirmation. A replay or a second selection adds no confirmation.
- Two competing buyers produce exactly one winner. If a different slot is still available, an occupied choice preserves the invitation without sending another message. When full, the simulator sends the case to sales.
- A simulated delivery failure creates no booking. A forced booking write failure rolls back the local message. These guarantees depend on both writes sharing SQLite. A real external provider would need a different delivery protocol.
- Opt-out before selection prevents reservation. Opt-out after confirmation preserves the audit record and suppresses further automation. A code without an invitation never reserves a slot.
- Additional withdrawal and cancellation verbs clear stale funding or deadlines. The separate two-turn budget withdrawal and Tuesday call test preserves the project deadline. Phrasing outside the vocabulary can still fail. The historical draft has not been rerun as evidence of improvement.
- Provider payload tests use mocks. An explicit transport check rejects direct Meta sends. No live meeting or message is produced.

## Limits

Slots belong to one fixed fictional week. There is no time-zone conversion or rescheduling. The prototype assumes one project per verified identity, although sender ownership is only simulated. The two outreach limit can prevent further qualification after repeated partial replies. The historical sample is small and AI-labelled. The human-labelled holdout remains unscored.
