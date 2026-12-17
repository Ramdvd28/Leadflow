# Leadflow

A local sales desk for a technology consultancy. It turns Instagram-style DMs and website forms into deduplicated SQLite records, qualifies the project and routes the next step. **Every reply and booking in the demo is simulated.** Use synthetic contacts only.

[Watch the captioned walkthrough](Leadflow-demo.mp4) · [Browse the offline snapshot](demo.html) · [Read the scoring rubric](Rubric.md) · [See the booking checks](Booking-checks.md)

## Run from a clean clone

Use Python 3.11. From the repository root create a virtual environment with `python -m venv .venv`. Activate it with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS and Linux. No keys, model weights or local dependency folders are required for the following commands.

```sh
pip install -r requirements.txt
python -m unittest -q
python booking_demo.py
python server.py --mode rules --db demo.db --open
```

The dashboard opens at http://127.0.0.1:8765. Keep it on loopback. Stop it with Ctrl+C. Use a different database filename to restart with both demonstration slots free. To try a disposable seeded inbox, use `python server.py --mode demo --open` or double-click Start-demo.cmd on Windows after installation. Demo mode uses saved responses for matching synthetic examples and rules for other inputs. The recording uses rules with twelve preloaded synthetic leads.

**Recommended for this local walkthrough:** pass `--mode rules` explicitly. The existing server and CLI defaults still use local Qwen. In the small [Phase 2 comparison](Phase2.md), Python already resolved budget and timeline. Qwen added latency and missed one service the rules accepted. That finding is specific to the constrained choices and provisional AI labels in that run. The model remains available for extraction and evaluation.

## Try the conversation

Choose **New lead** and use the same synthetic contact, such as `mira@example.test`, on every turn. Switch from Instagram to Website on turn two. The shared email links both events to one lead.

|Turn|Incoming text|Expected action|
|---|---|---|
|1|We need a website.|Warm. Ask for budget and timing.|
|2|The agency quoted ₹40k, but our approved budget is ₹90k. Next week.|Hot. Offer the available fictional slot codes.|
|3|SIM-A|Confirm Tuesday 15:00 IST in the simulator and log one confirmation.|
|4|SIM-A|Record the duplicate without sending anything.|
|5|STOP|Suppress subsequent automation, retaining the earlier simulated booking for audit.|

Check **Messages** for the confirmation and **Trace** for state transitions. Submit a different Hot buyer and try the occupied code. The app rejects it and shows the remaining choice. Free-form preferences such as Tuesday 3pm IST go to sales. Only a valid code from an invited buyer can confirm a simulated slot.

The dashboard polls every six seconds, pausing while a review or capture form is open. **Review** records a corrected label and an outcome without sending a reply. Sales ownership persists. The original prediction remains in history. The standalone demo.html is a read-only synthetic snapshot generated with `python demo.py`.

## Workflow

```mermaid
flowchart TD
 I[Instagram DM] --> N[Normalize identity and event ID]
 W[Website form] --> N
 A[WhatsApp style text] --> N
 N --> D{Already processed or suppressed?}
 D -->|Yes| X[No outreach]
 D -->|No| G{Safety and consent}
 G -->|Stop| O[OptedOut]
 G -->|Sensitive or injection| R[Sales review]
 G -->|Eligible| E[Resolve source evidence]
 E --> Q{Extraction mode}
 Q -->|Qwen| V[Validate constrained JSON]
 V -->|Malformed| T[Repair and retry]
 T -->|Within limit| V
 T -->|Exhausted| F[Incident and review]
 V -->|Valid| C[(SQLite CRM)]
 Q -->|Rules| C
 C --> S[Python score and confidence]
 S -->|Uncertain or conflict| R
 S -->|Cold poor fit| P[Park]
 S -->|Warm| H[Ask up to two questions]
 H -->|New reply| N
 S -->|Hot| M[Offer mock slots]
 M -->|Selection| B{Available and still eligible?}
 B -->|Yes| K[Commit reservation and confirmation together]
 B -->|Occupied| U[Show remaining options or hand off]
 R --> L[Save corrected label]
 L -->|Future confidence| S
 C -->|Write retries exhausted| J[Dead letter log]
 K -->|Simulated delivery failure| F
```

## Design and operating boundaries

- Python owns permissions, scoring, routing and the message cap. The optional Qwen model selects allowed phrases. [Prompt versions and schemas](prompts/README.md) document which values Python resolves. Unknown is distinct from an omitted field on a later turn. Conflicts clear stale evidence and trigger review.
- SQLite stores leads, normalized aliases, current evidence with source event IDs, the latest inbound text, activity history, messages, feedback and mock bookings. The workflow uses BEGIN IMMEDIATE so availability checks and confirmation writes share a transaction. It also holds the writer lock during inference, which limits throughput.
- Shared normalized email, phone or account alias links channels. Disjoint identities stay separate. Conflicts go to sales. Source plus event ID identifies a replay. Identical normalized text is suppressed indefinitely per lead. This can suppress a legitimate repeated request.
- A lead may receive up to two automated outreach messages and one additional confirmation for a selected mock slot. No reminders run. Silence preserves a conservative score. Two fictional slots exist per database, with no dates, rollover, external calendar, cancellation or rescheduling. Opt-out terminates automation.
- Each model request has a 20-second timeout. Failed model validation, simulated delivery and operational database errors get up to three attempts. Exhaustion triggers review or a hashed entry in deadletters.log for operator replay. The source must retain the original payload. No credentials or databases are distributed.
- Events use hashes and masked model output presence. SQLite contains synthetic contact and project text in clear form. Do not put customer data in this prototype. The [adapter notes](Integrations.md) describe mocked transport checks and optional telemetry. Keep external credentials unset.

## CLI and model setup

The CLI reads one JSON object per line. See [examples.jsonl](examples.jsonl) for both input formats. In PowerShell use `Get-Content examples.jsonl | python run.py --rules --db sample.db`. In a POSIX shell use `python run.py --rules --db sample.db < examples.jsonl`. Inspect pending reviews with `python run.py --queue --db sample.db`.

## Live local inference

For model mode download [llama.cpp b13415](https://github.com/ggml-org/llama.cpp/releases/tag/b13415) and [Qwen2.5 0.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf) separately. The measured GGUF SHA256 is `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`. With llama-server on PATH, run this from the model directory.

```sh
llama-server -m qwen2.5-0.5b-instruct-q4_k_m.gguf -t 6 -c 4096 -np 1 --host 127.0.0.1 --port 18088 --alias qwen-local
```

In another activated terminal run `python server.py --mode qwen --db local.db --open`. Missing inference results route to review after retries. No model download is needed to read the saved reports.

## Results and reproducibility

|Study|What it measures|How to inspect|
|---|---|---|
|[Original evaluation](Evaluation.md)|122 synthetic events, two prompts, calibration and 46-event test split|[Event results](results.json) and [failure analysis](Analysis.md)|
|[Frozen Phase 2](Phase2.md)|38 separately labelled AI-draft turns, four paths, accuracy, invitations, handoffs and latency|[Disagreements](Phase2-counts.md) and [fresh model captures](phase2-results.json)|
|[Current booking checks](Booking-checks.md)|State, concurrency, durability, message caps, revocation and opt-out|Run the unit tests and booking_demo.py|

The original evaluation uses the original/ implementation and the two-prompt responses.jsonl. To reproduce it in a disposable checkout, run `python evaluate.py`. It rewrites local report files and calibration.json. To refresh the original prompt captures there, run `python sample.py` first with Qwen running. Phase 2 uses original/ and phase2_frozen/ independently of the current workflow. Follow the [comparison instructions](Phase2.md) to recompute counts or rerun inference without overwriting the saved run. The later policy checks are separate. No independently human-labelled test results are claimed.

[Mini PRD](PRD.md) · [Reflection](Reflection.md) · [Integration limits](Integrations.md)

**AI assistance disclosure.** OpenAI Codex generated and revised the code, synthetic examples, tests, documentation, evaluation tooling and captioned recording. It ran local tests and Qwen inference. RURU drafted the separate Phase 2 challenge and provisional labels. The applicant provided requirements and review decisions. The labelled examples have no independent human adjudication. Runtime Qwen is optional for the rules walkthrough.
