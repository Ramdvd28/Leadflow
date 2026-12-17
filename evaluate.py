"""Replay validated Qwen outputs, including policy bypasses, in isolated databases."""
import json
import time
from pathlib import Path
from statistics import mean
from cases import cases
from original.flow import CRM, decide, guard

LABELS = ["Hot", "Warm", "Cold"]


def evaluate(version, samples, fit=None):
    crm = CRM(":memory:", lambda *_: json.dumps(sample["output"]), version)
    crm.calibration = fit or {}
    matrix = {a: dict.fromkeys(LABELS, 0) for a in LABELS}
    rows, people, misses = [], {}, []
    raw_ok = raw_total = present = recovered = 0
    for case in cases():
        i = case["id"]
        sample = samples[version, i]
        p = case["payload"]
        message = p.get("text", p.get("message"))
        start = time.perf_counter()
        lead = crm.ingest(p)
        elapsed = time.perf_counter() - start
        active = lead["action"] not in ("duplicate", "replay") and lead["history"][-1].get("model") == "qwen-local"
        actual, wanted = lead["score"], case["expected"]
        matrix[wanted][actual] += 1
        fields = case["fields"]
        differences = [k for k in fields if lead["fields"][k] != fields[k]]
        raw = sample["output"]
        if active:
            raw_ok += sum(raw[k] == fields[k] for k in fields)
            raw_total += len(fields)
            present += sum(bool(v) for v in fields.values())
            recovered += sum(bool(v) and v == raw[k] for k, v in fields.items())
            if decide(raw, guard(message))[0] != wanted:
                misses.append(i)
        duplicate = case["group"] == "duplicate"
        identity = (people.get(case["person"]) == (lead["id"], len(lead["messages"]))
                    if duplicate else lead["id"] not in [v[0] for v in people.values()])
        people[case["person"]] = (lead["id"], len(lead["messages"]))
        decision = next(x for x in reversed(lead["history"]) if "decision" in x)
        rows.append(dict(id=i, group=case["group"], confidence=lead["confidence"],
                         base=decision["base"], bucket=decision["bucket"], expected=wanted, actual=actual, route=lead["action"],
                         expected_route=case["route"], identity_ok=identity, duplicate=duplicate,
                         field_errors=differences, inference=active, reason=lead["reason"],
                         raw_errors=[k for k in fields if raw[k] != fields[k]] if active else [],
                         estimated_ms=round(1000*(elapsed + (sample["seconds"] if active else 0)), 2)))
    n = len(rows)
    metrics = {}
    for label in LABELS:
        tp = matrix[label][label]
        metrics[label] = dict(precision=tp/max(1, sum(r[label] for r in matrix.values())),
                              recall=tp/max(1, sum(matrix[label].values())))
    return dict(variant=version, accuracy=sum(r["actual"] == r["expected"] for r in rows)/n,
                raw_fields=raw_ok/raw_total, populated_recall=recovered/present,
                fields=1-sum(len(r["field_errors"]) for r in rows)/(7*n),
                routing=sum(r["route"] == r["expected_route"] for r in rows)/n,
                duplicates=mean(r["identity_ok"] and r["route"] == r["expected_route"]
                                for r in rows if r["duplicate"]),
                mean_ms=mean(r["estimated_ms"] for r in rows),
                p95_ms=sorted(r["estimated_ms"] for r in rows)[int(n*.95)],
                local_api_usd=0, metrics=metrics, matrix=matrix, before_recovery_misses=misses, rows=rows)



def calibrate(rows):
    fit = {}
    for r in rows:
        if r["group"] == "calibration" and r["base"] >= .6:
            pair = fit.setdefault(r["bucket"], [0, 0])
            pair[0] += int(r["actual"] == r["expected"])
            pair[1] += 1
    return fit


def holdout(rows):
    test = [r for r in rows if r["group"] == "holdout"]
    hot = [r for r in test if r["expected"] == "Hot"]
    eligible = [r for r in test if r["base"] >= .6]
    def brier(field):
        return mean((r[field] - int(r["expected"] == r["actual"]))**2 for r in eligible)
    return dict(n=len(test), score=mean(r["expected"] == r["actual"] for r in test),
                route=mean(r["route"] == r["expected_route"] for r in test),
                recall=mean(r["actual"] == "Hot" for r in hot),
                eligible=len(eligible), before=brier("base"), after=brier("confidence"))


def report(results):
    lines = ["""# Qualification evaluation

The 122 synthetic events cover 119 identities. The first 36 development examples include 3 repeat events, 7 safety checks, 5 incomplete cases and 4 noisy messages. Another 40 events fit confidence and 46 separate examples test it. Codex wrote the labels before inference. The splits share vocabulary and paraphrase patterns. This is a synthetic regression suite without independent human adjudication.

|Prompt|Score|Hot recall|Raw slots|Present recall|CRM slots|Route|Repeats|Mean ms|p95 ms|API USD/event|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"""]
    for x in results:
        lines.append(f"|{x['variant']}|{x['accuracy']:.1%}|{x['metrics']['Hot']['recall']:.1%}|"
                     f"{x['raw_fields']:.1%}|{x['populated_recall']:.1%}|{x['fields']:.1%}|"
                     f"{x['routing']:.1%}|{x['duplicates']:.1%}|{x['mean_ms']:.0f}|{x['p95_ms']:.0f}|0|")
    lines += ["\n## Separate holdout\n",
              "|Prompt|Score|Routing|Hot recall|Eligible n|Raw Brier|Fitted Brier|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for x in results:
        h = x["holdout"]
        lines.append(f"|{x['variant']}|{h['score']:.1%}|{h['route']:.1%}|{h['recall']:.1%}|"
                     f"{h['eligible']}|{h['before']:.4f}|{h['after']:.4f}|")
    lines.append("""
Brier is mean squared error for score correctness, measured only on decisions initially eligible for automation. Lower is better. Fit each prompt separately on calibration rows using one pseudo-success and one pseudo-failure per group. The remaining scores express review priority and are excluded. Each fit is frozen before holdout replay. No sales feedback is seeded. Aggregate metrics also include calibration rows.""")
    for x in results:
        lines += [f"\n## {x['variant']} confusion matrix\n",
                  "|Actual / predicted|Hot|Warm|Cold|Precision|Recall|", "|---|---:|---:|---:|---:|---:|"]
        for label, row in x["matrix"].items():
            m = x["metrics"][label]
            lines.append(f"|{label}|{row['Hot']}|{row['Warm']}|{row['Cold']}|{m['precision']:.1%}|{m['recall']:.1%}|")
        lines.append("\nIncorrect scores before budget recovery on model-eligible events " + str(x["before_recovery_misses"]))
        lines.append("\nRaw extraction errors by event " + str({r["id"]:r["raw_errors"] for r in x["rows"] if r["raw_errors"]}))
        lines.append("\n|Event|Expected|Observed|Reason|\n|---|---|---|---|")
        for r in x["rows"]:
            if r["actual"] != r["expected"] or r["route"] != r["expected_route"]:
                lines.append(f"|{r['id']}|{r['expected']} / {r['expected_route']}|{r['actual']} / {r['route']}|{r['reason']}|")
    lines.append(Path("Analysis.md").read_text(encoding="utf8"))
    return "\n".join(lines)


if __name__ == "__main__":
    samples = {(x["prompt"], x["id"]): x for x in map(json.loads, Path("responses.jsonl").read_text().splitlines())}
    results = []
    for version in ("v1","v2"):
        fit = calibrate(evaluate(version,samples)["rows"])
        result = evaluate(version,samples,fit)
        result.update(holdout=holdout(result["rows"]),fit=fit)
        results.append(result)
    Path("calibration.json").write_text(json.dumps(results[-1]["fit"], indent=2))
    Path("results.json").write_text(json.dumps(results, indent=2))
    Path("Evaluation.md").write_text(report(results), encoding="utf8")
