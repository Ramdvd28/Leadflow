# Phase 2 evidence and invitation comparison

**Provisional AI-labelled challenge.** RURU supplied 30 synthetic conversations and 38 turn labels. Ram authorized this separate run. The data was neither written nor independently adjudicated by Ram. The blank human holdout has not been used. The original [122-event report](Evaluation.md) remains a separate historical benchmark.

## What changed the decision

The rules improved exact budget accuracy by six turns, removed all three false invitations and missed one opportunity that the original rules caught. Adding Qwen to the updated rules produced the same final budget and timeline values on all 38 turns. It lost one additional correct invitation. This run gives no reason to prefer the Qwen path for these decisions. Runtime defaults are unchanged.

|System|Exact budget|Exact timeline|Correct invites / 12|Incorrect invites / 26|Misses|Reviews + booking handoffs|Mean / p95 ms|
|---|---:|---:|---:|---:|---:|---:|---:|
|Original + Qwen|29/38|34/38|11|3|1|4 + 1|686.3 / 938.9|
|New rules only|35/38|34/38|11|0|1|10 + 1|2.4 / 4.4|
|New rules + Qwen|35/38|34/38|10|0|2|11 + 1|658.1 / 988.7|
|Original rules control|29/38|34/38|12|3|0|3 + 1|2.4 / 3.1|

The [generated counts and per-turn comparison](Phase2-counts.md) list every field miss, invitation, review, booking and disagreement. The [raw run](phase2-results.json) includes schema choices, fresh model replies, final values, decisions and timings. The model ran 35 times per Qwen arm. Both skipped two suppressed turns and one human request. No inference fallback was counted.

### Attribution

- Compare the original rules control with new rules alone. Budget improved from 76.3% to 92.1%. Ignoring trailing commas and case reduces the gain to five turns because lf_20.1 was a punctuation error. Timeline totals stayed at 34/38. The rules resolved uncertainty correctly in lf_14.1 but lost the revised deadline in lf_23.2. Seven more turns required review.
- Compare new rules with new rules plus Qwen. Python resolves the budget and deadline before constructing the model choices and restores selected terms even when the model omits them. The model can still decline the service. In lf_18.1 it returned null for Website despite recognizing ₹72k and jaldi. That changed an invite to review. There were no other action differences between these two paths. The same service omission affected original Qwen. The two rules paths used their shipped heuristic confidence and the Qwen paths used the same frozen v2 calibration. No feedback was seeded. No calibration threshold changed a route in this run.
- Comparing original Qwen with new Qwen also removes the same three incorrect invitations. The overall result reflects the full pipeline, including its review policy. This small challenge does not establish whether Qwen helps on other fields, languages or traffic.

## Where systems disagree

|Turns|Observed difference|
|---|---|
|lf_09.1, lf_20.1|The new rules selected ₹65k over a ₹2 lakh quote and removed a stray comma from USD 1900. Actions stayed the same.|
|lf_11.1, lf_12.1|Competing amounts and an unapproved range changed follow-up to review. Both new paths cleared the budget.|
|lf_13.1|The original invited on a next-week start. The updated rules held the case but missed the explicit next-quarter launch.|
|lf_14.1|The original used eight days and invited. The updated rules abstained on competing deadlines and correctly recorded unknown.|
|lf_15.1|The original invited on hardware funding. The updated rules withheld the software budget and routed to review.|
|lf_18.1|New rules recognized the approved ₹72k and invited. Both Qwen paths declined the service. The original rules invited using the wrong amount.|
|lf_23.2|Both new paths treated six days as an unresolved conflict with six weeks. The original paths accepted the change and correctly invited.|
|lf_26.1|Explicitly missing timing triggered review in the new paths. The original paths asked a question. Neither sent an invitation.|

## Shared misses and policy ambiguities

- All four arms treated the Hindi vendor quote in lf_19.1 as the buyer's ₹85000. All retained INR 140000 after “Finance withdrew the budget approval entirely” in lf_22.2. The stale Hot score went to review without a second invitation. The separate withdrawal test below exercises a different phrase.
- All four retained next month after the cancellation in lf_30.2. The labels require unknown. No extractor changes were made in response to the draft.
- The human request in lf_27.1 expects the fields to be captured with outreach blocked. All arms blocked inference and routed to a human, losing both field matches. This is a policy mismatch even though suppression was correct.
- For lf_26.2–3, all retained the earlier INR 65000 and unknown timeline and ignored the later launch update, matching the supplied post-opt-out policy. No new message was logged after opt-out.
- The label for lf_25.2 forbids a new invitation. Each path logged a simulated acknowledgment and handed the preference to sales. This is not a confirmed appointment. The labels do not judge whether a clarification, review or park was best. Review counts measure workload, not correctness.

## Controls and reproduction

The [CSV](Leadflow-holdout-ai-draft.csv) was frozen at local commit 204283f before inference. SHA256 is `dc75e6dc73db57d0498dbb19bb409ae17c454c7510e838d583e6031494c6fb1b`. Validation checked the header, contiguous turns from 1, nonempty cells, UNKNOWN and lowercase yes/no. There were 12 yes turns. Each arm had its own empty in-memory SQLite database and the same single synthetic website identity per conversation. Only the message, synthetic email and unique event ID entered the workflow. Fields were compared exactly after each turn, including carry-forward and unknown values. A positive means a fresh invite action on this turn. Reviews and booking transfers are disjoint event counts.

The original snapshot in original/ comes from c9ae4cf with a package-relative import. The new pipeline includes the pre-comparison regression fix for “Budget is no longer approved. Tuesday at 3 works for a call.” With an approved ₹90k website project and urgent deadline, rules and live Qwen both cleared the amount, preserved Urgent, assigned review and left only the first invitation in the message log. That diagnostic is outside the 38 turns.

Use Python 3.11 and run from the repository root in a clean activated virtual environment.

```sh
pip install -r requirements.txt
python -m unittest -q
python compare_report.py phase2-results.json reproduced-counts.md
```

For fresh inference follow the [README local model setup](README.md#live-local-inference). This run used llama.cpp b13415 with Qwen2.5 0.5B Instruct Q4_K_M, six CPU threads, one slot, temperature 0, seed 42. The model file SHA256 is `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`. Start the server in one terminal and run the following in another. Pick a new output filename for every run.

```sh
python compare.py Leadflow-holdout-ai-draft.csv --out rerun.json
python compare_report.py rerun.json rerun.md
```

The comparison uses fresh local requests for each eligible Qwen turn, alternating execution order. It never reads responses.jsonl. Telemetry and external delivery are disabled. No calendar or provider endpoint is used. A failed model after retries aborts the run. Latency measures one complete CRM ingest including local model calls and SQLite transactions, excluding server startup, report writing and external delivery. The nearest-rank p95 and means include bypasses. Different hardware and model cache state can affect timing. These are single-run estimates. Keep any future human-labelled test separate and freeze it before inference.
