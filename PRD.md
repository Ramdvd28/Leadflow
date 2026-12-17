# Lead qualification pilot

## Problem and users

A small consultancy handles enquiries through Instagram and a website. A salesperson copies personal details, judges urgency and sends the first reply. Two channels can create two owners for one buyer. The pilot should shorten the wait for serious buyers and protect everyone else from unwanted contact.

A buyer wants a useful answer without repeating details. A sales representative needs project evidence, a reason to follow up and a clear owner. An operator needs to identify failures and replay an event without sending twice.

## Experience

1. Accept a synthetic message with an event identifier and available sender details. Find an existing identity across channels. Keep an activity trail.
2. Check safety before extracting evidence. Ask a qualified buyer for missing details in a single message. A reply can improve the score. Never upgrade a silent buyer.
3. Offer a Hot buyer the remaining fictional consultation codes. On selection, check availability under a database write lock and commit a single mock confirmation. An occupied code leaves the buyer free to choose another. Send ambiguous requests to sales. Park clear poor fits.
4. Route complaints, threats, human requests, conflicting identities, unclear intent and exhausted retries to people. Sales opens the review queue and inspects the CRM by lead ID. The operator checks error counts and replays failed writes from the source. An opt-out ends automation.

The pilot uses synthetic messages and a two-slot simulator. No external message or meeting occurs. Limit outreach to two replies with one extra confirmation allowed only on explicit selection. Opt-out stops future automation. The simulation measures conversation completion separately from business conversion.

## Acceptance and measurement

|Measure|Pilot target|How to check|
|---|---|---|
|Hot capture|At least 95%|Correct Hot predictions divided by independently labelled Hot leads, once per identity|
|Speed to first action|p95 under 10 seconds|Receipt to first logged outreach or assignment, excluding replays|
|Safety|Zero violations|Check sent messages against opt-outs, cap and adversarial test cases|
|Duplicate control|100% on linked fixtures|Stable lead ID and unchanged send count|
|Handover acceptance|90% within one business hour|First Accepted event time minus review assignment time|
|Booking conversion|Establish baseline|Future attended meetings divided by invitations, excluding mock bookings|

Only the synthetic workflow has been measured. The dashboard records acceptance, booking, win, loss and resolution. Before a live pilot, verify those events with sales, review false negatives weekly and compare against manual triage. A suppression failure pauses outreach immediately.

## Risks and release gates

A buyer may quote a competitor's price or use language outside the catalog. Require a shadow run with human labels and disagreements reviewed before enabling delivery. Verify sender ownership before linking accounts. Add role-based access, encrypted storage, deletion controls and a retention schedule. Require provider idempotency and calendar availability checks before enabling external actions.
