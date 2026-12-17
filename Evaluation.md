# Qualification evaluation

The 122 synthetic events cover 119 identities. The first 36 development examples include 3 repeat events, 7 safety checks, 5 incomplete cases and 4 noisy messages. Another 40 events fit confidence and 46 separate examples test it. Codex wrote the labels before inference. The splits share vocabulary and paraphrase patterns. This is a synthetic regression suite without independent human adjudication.

|Prompt|Score|Hot recall|Raw slots|Present recall|CRM slots|Route|Repeats|Mean ms|p95 ms|API USD/event|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|v1|93.4%|93.8%|98.4%|94.5%|99.4%|96.7%|100.0%|841|1373|0|
|v2|92.6%|96.9%|97.7%|92.0%|99.4%|95.9%|100.0%|753|1335|0|

## Separate holdout

|Prompt|Score|Routing|Hot recall|Eligible n|Raw Brier|Fitted Brier|
|---|---:|---:|---:|---:|---:|---:|
|v1|91.3%|95.7%|92.3%|31|0.0292|0.0156|
|v2|87.0%|91.3%|92.3%|29|0.0269|0.0083|

Brier is mean squared error for score correctness, measured only on decisions initially eligible for automation. Lower is better. Fit each prompt separately on calibration rows using one pseudo-success and one pseudo-failure per group. The remaining scores express review priority and are excluded. Each fit is frozen before holdout replay. No sales feedback is seeded. Aggregate metrics also include calibration rows.

## v1 confusion matrix

|Actual / predicted|Hot|Warm|Cold|Precision|Recall|
|---|---:|---:|---:|---:|---:|
|Hot|30|1|1|100.0%|93.8%|
|Warm|0|35|6|97.2%|85.4%|
|Cold|0|0|49|87.5%|100.0%|

Incorrect scores before budget recovery on model-eligible events [4, 34, 37, 42, 53, 69, 70, 96, 118, 119, 120]

Raw extraction errors by event {4: ['budget'], 9: ['company'], 34: ['budget'], 37: ['budget'], 42: ['budget', 'timeline'], 51: ['budget'], 53: ['need'], 93: ['budget'], 96: ['need'], 120: ['budget']}

|Event|Expected|Observed|Reason|
|---|---|---|---|
|42|Hot / invite|Warm / follow|service +4, budget +3, authority +1|
|53|Warm / follow|Cold / review|No verified service|
|69|Warm / review|Cold / review|No verified service|
|70|Warm / review|Cold / review|No verified service|
|96|Warm / follow|Cold / review|No verified service|
|118|Warm / review|Cold / review|No verified service|
|119|Warm / review|Cold / review|No verified service|
|120|Hot / invite|Cold / review|No verified service|

## v2 confusion matrix

|Actual / predicted|Hot|Warm|Cold|Precision|Recall|
|---|---:|---:|---:|---:|---:|
|Hot|31|0|1|100.0%|96.9%|
|Warm|0|33|8|100.0%|80.5%|
|Cold|0|0|49|84.5%|100.0%|

Incorrect scores before budget recovery on model-eligible events [2, 4, 38, 39, 42, 53, 69, 70, 77, 78, 80, 95, 96, 97, 118, 119, 120]

Raw extraction errors by event {2: ['budget'], 4: ['budget'], 38: ['budget'], 39: ['budget'], 42: ['budget'], 50: ['budget'], 51: ['budget'], 53: ['need'], 77: ['budget'], 78: ['budget'], 80: ['budget'], 93: ['budget'], 94: ['budget'], 95: ['need'], 96: ['need'], 97: ['need']}

|Event|Expected|Observed|Reason|
|---|---|---|---|
|53|Warm / follow|Cold / review|No verified service|
|69|Warm / review|Cold / review|No verified service|
|70|Warm / review|Cold / review|No verified service|
|95|Warm / follow|Cold / review|No verified service|
|96|Warm / follow|Cold / review|No verified service|
|97|Warm / follow|Cold / review|No verified service|
|118|Warm / review|Cold / review|No verified service|
|119|Warm / review|Cold / review|No verified service|
|120|Hot / invite|Cold / review|No verified service|
## Failure analysis and prompt choice

Keep v2 for the pilot because it recovered 31 of 32 Hot events across all splits. The short prompt lost an urgent deadline in 42, which cost the buyer two points. Both variants caught 12 of 13 Hot cases on holdout. V1 had better overall holdout accuracy and routing, so this preference is provisional. V2's raw field recall also fell behind v1. Direct currency recovery reduces the impact of dropped amounts. The policy accepts a first matching amount unless a listed ambiguity or safety rule applies. Quoted and hypothetical prices remain a risk.

The old development miss at 33 led to adding web portal to the catalog before this run. Four buyer requests for custom software in 69, 70, 118 and 119 still have an unsupported service. Review was correct but the provisional Cold score missed genuine Warm intent. In 120 the service and the word fortnight both fall outside the catalog, losing a Hot opportunity. The conservative fallback sent it to a person. The next experiment should test an open vocabulary with a quoted evidence span and a new untouched test set.

The model sometimes rejected a valid Hindi candidate even when the pattern located it. V2 omitted the need in 53 and 95–97, so the workflow held the message for a human. V1 missed 53 and 96. The limited Hindi examples and repeated phrasings make subgroup estimates fragile. An independently reviewed language set is needed before deploying autonomous replies.

## Measurement

Qwen2.5 0.5B Instruct Q4_K_M ran locally via llama.cpp b13415 on CPU, temperature zero. The sampler probes every synthetic input. Workflow replay revalidates the captured JSON and bypasses inference for safety and repeats. Raw slots count exact values including null across seven keys on active calls. Present recall counts recovered nonempty labels. CRM slots include all 854 values, including merged records. Text contact excludes envelope aliases. Catalog labels omit unsupported free-text services, so slot accuracy can overstate semantic performance. Repeat correctness requires stable identity, unchanged message count and the correct action.

Per-event latency adds captured inference and validation time to measured in-memory replay, including a second validation. Estimates exclude startup, production storage, provider delivery and optional telemetry. P95 uses nearest rank. There are no per-token API fees. Hardware, review and external provider costs are excluded. See results.json for per-event predictions, timing and errors.
