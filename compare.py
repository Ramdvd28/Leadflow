"""Phase 2. Live local inference only. No fixture or provider delivery path."""
import argparse
import csv
import hashlib
import io
import json
import os
import time
from pathlib import Path

from original.flow import CRM as Original
from original.extract import ask as old_ask
from phase2_frozen.flow import CRM
from phase2_frozen.extract import ask

HEADER = ["case_id", "turn", "message", "budget", "timeline", "should_invite"]
DRAFT = "Leadflow-holdout-ai-draft.csv"
FROZEN = "dc75e6dc73db57d0498dbb19bb409ae17c454c7510e838d583e6031494c6fb1b"
ARMS = {"original_qwen": (Original, old_ask), "new_rules": (CRM, None),
        "new_qwen": (CRM, ask), "original_rules": (Original, None)}


def read_cases(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != HEADER:
        raise ValueError("Expected columns: " + ",".join(HEADER))
    rows, turns = [], {}
    for r in reader:
        if None in r or any(not v or not v.strip() or v.strip() != v for v in r.values()):
            raise ValueError(f"Row {reader.line_num}: empty, padded or extra cell")
        key = r["case_id"]
        expected = turns.get(key, 0) + 1
        if r["turn"] != str(expected) or (expected > 1 and rows[-1]["case_id"] != key):
            raise ValueError(f"Row {reader.line_num}: nonconsecutive turn")
        if r["should_invite"] not in ("yes", "no") or len(r["message"]) > 3000:
            raise ValueError(f"Row {reader.line_num}: invalid invitation or message")
        for name in ("budget", "timeline"):
            if r[name] != "UNKNOWN" and r[name].lower() in ("unknown","null","n/a","none","-"):
                raise ValueError(f"Row {reader.line_num}: use UNKNOWN")
        turns[key] = expected
        rows.append(r)
    if not rows:
        raise ValueError("No labelled turns")
    return rows


class Recorder:
    def __init__(self, request):
        self.request = request
        self.calls = []

    def __call__(self, prompt, text, schema):
        raw = self.request(prompt, text, schema)
        self.calls.append(dict(schema=schema, reply=raw))
        return raw


def compare(rows, arms=ARMS):
    dbs, models, results = {}, {}, []
    for name, (factory, request) in arms.items():
        model = Recorder(request) if request else None
        models[name] = model
        dbs[name] = factory(":memory:", model, version="v2")
    try:
        for i, row in enumerate(rows):
            key = row["case_id"]
            email = hashlib.sha256(key.encode()).hexdigest() + "@example.test"
            event = dict(submission=str(i+1), email=email, message=row["message"])
            outputs = {}
            # Alternate which Qwen variant runs first. Never reorder conversation turns.
            for name in (list(arms) if i % 2 == 0 else reversed(arms)):
                recorder = models[name]
                if recorder:
                    recorder.calls = []
                start = time.perf_counter_ns()
                item = dbs[name].ingest(event)
                ms = (time.perf_counter_ns()-start)/1e6
                trace = item["history"][-1]
                if len(trace.get("retries", [])) >= 3:
                    raise RuntimeError(f"{key} {name}: inference exhausted retries, refusing fallback metrics")
                outputs[name] = dict(id=item["id"], budget=item["fields"]["budget"],
                                     timeline=item["fields"]["timeline"], need=item["fields"]["need"],
                                     score=item["score"], reason=item["reason"], action=item["action"],
                                     owner=item["owner"], messages=len(item["messages"]),
                                     calls=recorder.calls if recorder else [], ms=round(ms, 4))
            results.append(dict(label=row, outputs=outputs))
    finally:
        for db in dbs.values():
            db.db.close()
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    for env in ("META_SEND","LANGFUSE_PUBLIC_KEY","LANGFUSE_SECRET_KEY"):
        os.environ.pop(env, None)
    raw = args.csv.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if args.csv.name == DRAFT and digest != FROZEN:
        raise ValueError("AI draft checksum changed")
    data = read_cases(raw)
    print(len(data),"turns,",len({r["case_id"] for r in data}),"conversations,",digest,flush=True)
    if args.out.exists():
        raise FileExistsError("Select a fresh result path")
    outcomes = compare(data)
    with args.out.open("x",encoding="utf8") as f:
        json.dump(dict(input_sha256=digest, rows=outcomes), f, ensure_ascii=False, indent=2)
