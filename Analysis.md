## Failure analysis and prompt choice

Keep v2 for the pilot because it recovered 31 of 32 Hot events across all splits. The short prompt lost an urgent deadline in 42, which cost the buyer two points. Both variants caught 12 of 13 Hot cases on holdout. V1 had better overall holdout accuracy and routing, so this preference is provisional. V2's raw field recall also fell behind v1. Direct currency recovery reduces the impact of dropped amounts. The policy accepts a first matching amount unless a listed ambiguity or safety rule applies. Quoted and hypothetical prices remain a risk.

The old development miss at 33 led to adding web portal to the catalog before this run. Four buyer requests for custom software in 69, 70, 118 and 119 still have an unsupported service. Review was correct but the provisional Cold score missed genuine Warm intent. In 120 the service and the word fortnight both fall outside the catalog, losing a Hot opportunity. The conservative fallback sent it to a person. The next experiment should test an open vocabulary with a quoted evidence span and a new untouched test set.

The model sometimes rejected a valid Hindi candidate even when the pattern located it. V2 omitted the need in 53 and 95–97, so the workflow held the message for a human. V1 missed 53 and 96. The limited Hindi examples and repeated phrasings make subgroup estimates fragile. An independently reviewed language set is needed before deploying autonomous replies.

## Measurement

Qwen2.5 0.5B Instruct Q4_K_M ran locally via llama.cpp b13415 on CPU, temperature zero. The sampler probes every synthetic input. Workflow replay revalidates the captured JSON and bypasses inference for safety and repeats. Raw slots count exact values including null across seven keys on active calls. Present recall counts recovered nonempty labels. CRM slots include all 854 values, including merged records. Text contact excludes envelope aliases. Catalog labels omit unsupported free-text services, so slot accuracy can overstate semantic performance. Repeat correctness requires stable identity, unchanged message count and the correct action.

Per-event latency adds captured inference and validation time to measured in-memory replay, including a second validation. Estimates exclude startup, production storage, provider delivery and optional telemetry. P95 uses nearest rank. There are no per-token API fees. Hardware, review and external provider costs are excluded. See results.json for per-event predictions, timing and errors.
