"""Combine graded runs: mean and range of each metric across replicate runs.

  python3 -m harness.aggregate --runs results,results_run2,results_run3 --out results_summary.md
"""
import argparse
import glob
import json
import os
import statistics

SYSTEMS = ["A_plain_rag", "B_strict_ontology", "C_soft_ontology"]


def metrics(run, system, tag=""):
    g = [json.loads(l) for l in open(os.path.join(run, f"graded_{system}{'_' + tag if tag else ''}.jsonl"))]
    p = [json.loads(l) for l in open(os.path.join(run, f"predictions_{system}.jsonl"))]
    out = {}
    for sp in ["in_schema", "out_of_schema", "drift", "gradual_drift"]:
        rs = [r for r in g if r["split"] == sp and r["type"] != "abstain"]
        if sp == "out_of_schema":
            rs = [r for r in rs if r["type"] == "text"]
        if rs:
            out[f"acc_{sp}"] = 100 * sum(r["correct"] for r in rs) / len(rs)
    for k in ("correct", "correct_refusal", "refused", "incomplete", "confident_wrong"):
        out[k] = sum(r["outcome"] == k for r in g)
    out["confident_wrong_pct"] = 100 * out["confident_wrong"] / len(g)
    out["cost_per_1000"] = 1000 * sum(x["usage"]["cost_usd"] for x in p) / len(p)
    out["n"] = len(g)
    return out


def main():
    global SYSTEMS
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", default="", help="aggregate a regrade, e.g. openai")
    ap.add_argument("--systems", default=",".join(SYSTEMS), help="comma-separated system names")
    a = ap.parse_args()
    SYSTEMS = a.systems.split(",")
    runs = a.runs.split(",")
    per = {s: [metrics(r, s, a.tag) for r in runs] for s in SYSTEMS}
    keys = [k for k in per[SYSTEMS[0]][0] if k != "n"]
    lines = [f"Runs: {', '.join(runs)} (n = {per[SYSTEMS[0]][0]['n']} questions per run)\n",
             "| Metric | " + " | ".join(SYSTEMS) + " |", "| --- |" + " --- |" * len(SYSTEMS)]
    for k in keys:
        cells = []
        for s in SYSTEMS:
            v = [m[k] for m in per[s]]
            cells.append(f"{statistics.mean(v):.1f} ({min(v):.1f}–{max(v):.1f})")
        lines.append(f"| {k} | " + " | ".join(cells) + " |")
    text = "\n".join(lines)
    open(a.out, "w").write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
