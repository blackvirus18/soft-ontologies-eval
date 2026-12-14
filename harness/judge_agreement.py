"""How often a second judge agrees with the first on the model-graded questions (explanations, ambiguous counts).

  python3 -m harness.judge_agreement --runs results,results_run2,... --tag openai
"""
import argparse
import json
import os

SYSTEMS = ["A_plain_rag", "B_strict_ontology", "C_soft_ontology"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--tag", default="openai")
    a = ap.parse_args()
    agree = total = 0
    flips = []
    for run in a.runs.split(","):
        for s in SYSTEMS:
            base = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(run, f"graded_{s}.jsonl"))}
            other = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(run, f"graded_{s}_{a.tag}.jsonl"))}
            for qid, b in base.items():
                if b["type"] not in ("text", "multi") or b["outcome"] == "refused":
                    continue
                o = other[qid]
                total += 1
                if b["outcome"] == o["outcome"]:
                    agree += 1
                else:
                    flips.append(f"{run}/{s}/{qid}: {b['outcome']} -> {o['outcome']}")
    print(f"Judge agreement on model-graded answers: {agree}/{total} ({100 * agree / max(1, total):.1f}%)")
    for f in flips:
        print("  ", f)


if __name__ == "__main__":
    main()
