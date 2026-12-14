"""Run the systems over the evaluation questions.

  python3 -m harness.run --data dataset --systems A,B,C [--limit 10] [--workers 4]

Predictions are appended to results/predictions_<system>.jsonl; a rerun skips questions already done,
and model calls are cached, so an interrupted run resumes cheaply.
"""
import argparse
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from . import envfile

envfile.load()
from . import llm  # noqa: E402  (after .env so the provider and key are visible)
from .systems import SYSTEMS  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="dataset")
    ap.add_argument("--systems", default="A,B,C")
    ap.add_argument("--out", default="results")
    ap.add_argument("--ontology", default="", help="ontology file in <data>/ontology, e.g. ontology_v2.yaml")
    ap.add_argument("--limit", type=int, default=0, help="an evenly spaced sample of N questions (a cheap trial run)")
    ap.add_argument("--ids", default="", help="comma-separated question ids")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.ontology:
        os.environ["KESTREL_ONTOLOGY"] = a.ontology

    qs = [json.loads(l) for l in open(os.path.join(a.data, "questions", "questions_public.jsonl"))]
    if a.ids:
        keep = set(a.ids.split(","))
        qs = [q for q in qs if q["id"] in keep]
    if a.limit and a.limit < len(qs):        # evenly spaced, so a trial touches every split
        step = len(qs) / a.limit
        qs = [qs[int(i * step)] for i in range(a.limit)]
    os.makedirs(a.out, exist_ok=True)
    print(f"provider={llm.PROVIDER} model={llm.MODEL} questions={len(qs)} systems={a.systems}", flush=True)

    for key in a.systems.split(","):
        system = SYSTEMS[key](a.data)
        path = os.path.join(a.out, f"predictions_{system.name}.jsonl")
        done = set()
        if os.path.exists(path):
            done = {json.loads(l)["id"] for l in open(path)}
        todo = [q for q in qs if q["id"] not in done]
        print(f"\n{system.name}: {len(todo)} to run, {len(done)} already done", flush=True)
        lock = threading.Lock()
        cost = 0.0
        with open(path, "a") as f, ThreadPoolExecutor(a.workers) as pool:
            futs = {pool.submit(system.run, q["id"], q["question"]): q for q in todo}
            for n, fut in enumerate(as_completed(futs), 1):
                q = futs[fut]
                try:
                    r = fut.result()
                except SystemExit:
                    raise
                except Exception as e:  # keep going; the grader counts this as a wrong answer
                    r = {"id": q["id"], "system": system.name, "error": repr(e)[:500],
                         "answer": {"answer_text": "", "value": None, "items": None, "abstain": False, "citations": []},
                         "usage": llm.Usage().as_dict(), "latency_s": 0}
                with lock:
                    f.write(json.dumps(r, default=str) + "\n")
                    f.flush()
                    cost += r["usage"]["cost_usd"]
                if n % 10 == 0 or n == len(todo):
                    print(f"  {n}/{len(todo)}  cost so far ${cost:.2f}", flush=True)
    print("\nDone. Next: python3 -m harness.grade --data", a.data, "--out", a.out)


if __name__ == "__main__":
    sys.exit(main())
