# Prompt pack and schema v1

The system message is [v1](v1.txt) or [v2](v2.txt). The short baseline tests whether schema constraints suffice. The default v2 explains negation, authority and Hinglish. A user JSON object separates the enquiry from allowed choices. [Repair](repair.txt) is appended on retry. There is no model-generated outreach.

The executable JSON Schema v1 lives in [extract.py](../extract.py) in schema(). Every field is required and extra keys are forbidden. Each enum accepts the offered source value or null. Missing or unresolved fields accept only null. The seven-key JSON structure is stable. Candidate selection is versioned separately. Generate an exact example with the following command from the repository root.

```sh
python -c "import json,extract as e; print(json.dumps(e.schema(e.candidates('Owner at Oak needs CRM in Pune next week for INR 90000')),indent=2))"
```

The keys are need, budget, timeline, role, company, location and contact. The last key only captures contact in the message. Structured sender aliases stay outside inference. Grammar-constrained decoding limits invention, and jsonschema checks the result again. The model can reject a candidate but cannot discover a second candidate. Scoring and safety decisions remain in flow.py. Preserve the Git revision with each evaluation because changes to candidate patterns change the model's choices.

## Evidence selection revisions

- Original v1 in original/ uses the first candidate for each key.
- Phase 2 in phase2_frozen/ compares budget and timeline spans, separates meeting preferences and saves literal source clauses.
- The local booking release in evidence.py also recognizes additional withdrawal and cancellation verbs. Calls and deadlines are evaluated separately. Only the selected term is offered to Qwen. Python restores verified project terms even when the model declines them. Other slots still use first matches.

The prompt files and temperature remain unchanged. The booking decision is pure Python. Only a complete slot-code reply can produce a simulated reservation. No prompt can call a calendar.

## Multilingual detection

The same v1 schema accepts exact Hindi service names, urgency terms and roles. A short Hinglish vocabulary supplements English patterns. The model may still decline an offered value. Devanagari input selects the Hindi reply templates. The guard checks normalized Unicode before model calls, including a small Hindi and Hinglish list for complaints, injection and opt-out. This is bounded vocabulary support. See events 53 and 95–97 for language-related misses in the measured run.
