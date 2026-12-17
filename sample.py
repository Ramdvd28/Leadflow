"""Capture local responses and timing for deterministic replay through the CRM."""
import json
import time
from cases import cases
from original.extract import extract, ask

if __name__ == "__main__":
    with open("responses.jsonl", "w", encoding="utf8") as out:
        for version in ("v1", "v2"):
            for case in cases():
                p = case["payload"]
                start = time.perf_counter()
                data, errors = extract(p.get("text", p.get("message")), version, ask)
                elapsed = time.perf_counter() - start
                if len(errors) == 3:
                    raise RuntimeError(errors)
                print(json.dumps(dict(id=case["id"], prompt=version, output=data,
                                      seconds=elapsed, errors=errors)), file=out, flush=True)
