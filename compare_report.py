"""Calculate metrics solely from a completed compare.py run."""
import json
import sys
from math import ceil
from statistics import mean
from pathlib import Path

NAMES = {"original_qwen":"Original + Qwen", "new_rules":"New rules",
         "new_qwen":"New + Qwen", "original_rules":"Original rules control"}


def metrics(rows, name):
    ids = {k: [] for k in ("budget_errors","timeline_errors","tp","fp","fn","reviews","booking")}
    times = []
    calls = 0
    for row in rows:
        y, p = row["label"], row["outputs"][name]
        key = f"{y['case_id']}.{y['turn']}"
        for field in ("budget","timeline"):
            if (p[field] if p[field] is not None else "UNKNOWN") != y[field]:
                ids[field+"_errors"].append(key)
        invite = p["action"] == "invite"
        if invite:
            ids["tp" if y["should_invite"]=="yes" else "fp"].append(key)
        elif y["should_invite"]=="yes":
            ids["fn"].append(key)
        if p["action"] in ("review","booking"):
            ids["reviews" if p["action"]=="review" else "booking"].append(key)
        times.append(p["ms"])
        calls += len(p["calls"])
    return dict(**ids, calls=calls, mean=mean(times), p95=sorted(times)[ceil(.95*len(times))-1])


def report(run):
    rows = run["rows"]
    n = len(rows)
    out = [f"Input SHA256 `{run['input_sha256']}`",
           f"\n{len(set(r['label']['case_id'] for r in rows))} conversations, {n} turns and "
           f"{sum(r['label']['should_invite']=='yes' for r in rows)} expected new invitations.\n",
           "|System|Budget|Timeline|TP|FP|FN|Review|Booking handoff|Model calls|Mean ms|p95 ms|",
           "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    details=[]
    for name, title in NAMES.items():
        m=metrics(rows,name)
        acc=[f"{n-len(m[f])}/{n} ({1-len(m[f])/n:.1%})" for f in ("budget_errors","timeline_errors")]
        counts=[str(len(m[k])) for k in ("tp","fp","fn","reviews","booking")]
        out.append("|"+"|".join([title,*acc,*counts,str(m["calls"]),f"{m['mean']:.1f}",f"{m['p95']:.1f}"])+"|")
        details.append(f"\n### {title}\n")
        for k, label in [("budget_errors","Budget misses"),("timeline_errors","Timeline misses"),
                         ("tp","Correct invites"),("fp","Incorrect invites"),("fn","Missed invites"),
                         ("reviews","Reviews"),("booking","Booking handoffs")]:
            details.append(f"- {label} — "+(", ".join(m[k]) or "none"))
    out += ["\n## Formatting sensitivity\n",
            "Secondary counts ignore case and trailing commas only. Exact matches above remain primary.\n"]
    for name, title in NAMES.items():
        counts = []
        for field in ("budget", "timeline"):
            def normalized(value):
                return (value or "UNKNOWN").rstrip(",").casefold()
            counts.append(sum(normalized(r["outputs"][name][field]) == normalized(r["label"][field])
                              for r in rows))
        out.append(f"- {title} — budget {counts[0]}/{n}, timeline {counts[1]}/{n}")
    out += ["\n## Disagreements and shared misses\n",
            "Each cell shows budget / timeline / action / score. The expected action only specifies whether to send a new invitation. A dash means unknown.\n",
            "|Case.turn|Expected|"+ "|".join(NAMES.values())+"|","|---|---|---|---|---|---|"]
    for row in rows:
        y=row["label"]
        preds=[row["outputs"][k] for k in NAMES]
        cells=[" / ".join([p["budget"] or "—",p["timeline"] or "—",p["action"],p["score"]]) for p in preds]
        if len(set(cells))==1 and all((preds[0][k] or "UNKNOWN")==y[k] for k in ("budget","timeline")) and (
                (preds[0]["action"]=="invite") == (y["should_invite"]=="yes")):
            continue
        expected=" / ".join([y["budget"],y["timeline"],y["should_invite"]]).replace("UNKNOWN","—")
        out.append("|"+"|".join([y["case_id"]+"."+y["turn"],expected,*cells])+"|")
    return "\n".join(out+details)+"\n"


if __name__=="__main__":
    src,dst=map(Path,sys.argv[1:])
    dst.write_text(report(json.loads(src.read_text(encoding="utf8"))),encoding="utf8")
