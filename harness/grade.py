"""Grade predictions against the gold answers and write the results table.

  python3 -m harness.grade --data dataset --out results [--judge keyword]

Explanations and the ambiguous order-count questions are graded by a model judge (the same provider as the run);
--judge keyword uses a crude word-overlap fallback that needs no model, for testing only.
"""
import argparse
import json
import os
import re
import statistics

from . import envfile

envfile.load()
from . import llm  # noqa: E402

GRADE_SYS = """You grade an answer against a list of required facts. A fact counts if the answer states it or
clearly paraphrases it; numbers must match approximately. Reply with one JSON object and nothing else:
{"facts": [true|false, ...]}  (one entry per required fact, in order)"""
MULTI_SYS = """You grade an answer to an ambiguous question. Reply with one JSON object and nothing else:
{"correct": true|false}"""
ABSTAIN_WORDS = ("not available", "not contain", "no information", "cannot be determined", "not in the", "no data",
                 "does not include", "not provided", "unable to", "doesn't contain", "isn't available", "not recorded")


JUDGE = {"provider": None, "model": None}


def judge_call(system, user, usage, max_tokens):
    return llm.complete(system, user, usage, "grade", max_tokens=max_tokens, provider=JUDGE["provider"], model=JUDGE["model"])


def norm(s):
    return re.sub(r"\s+", " ", str(s).strip().lower())


ALIASES = {}


def load_aliases(data):
    """Map product names and customer ids onto the identifiers the gold answers use (SKUs, customer names)."""
    import csv
    for r in csv.DictReader(open(os.path.join(data, "corpus", "data", "products.csv"))):
        ALIASES[norm(r["name"])] = norm(r["sku"])
    for r in csv.DictReader(open(os.path.join(data, "corpus", "data", "customers.csv"))):
        ALIASES[norm(r["customer_id"])] = norm(r["name"])


def canon(x):
    m = re.search(r"\b[A-Z]{3}-\d{3}\b", str(x))
    if m:
        return m.group(0).lower()
    s = norm(x)
    return ALIASES.get(s, s)


def numbers_in(text):
    return [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*\.?\d*", text or "")]


def num_ok(pred, gold, unit, tol):
    if unit == "%" and pred is not None and abs(pred) <= 1 and abs(gold) > 1:
        pred *= 100
    if tol == 0:
        return abs(pred - gold) <= (0.5 if float(gold).is_integer() else 0.011)
    return abs(pred - gold) <= abs(gold) * tol / 100 + 1e-9


def says_abstain(a):
    return bool(a.get("abstain")) or any(w in norm(a.get("answer_text", "")) for w in ABSTAIN_WORDS)


def judge_facts(question, facts, a, mode, usage):
    text = a.get("answer_text", "") or ""
    if mode == "keyword":
        words = lambda s: {w for w in re.findall(r"[a-z0-9%]+", s.lower()) if len(w) > 1}
        t = words(text)
        return [len(words(f) & t) >= max(1, len(words(f)) // 2) for f in facts]
    r = llm.parse_json(judge_call(GRADE_SYS, f"QUESTION: {question}\nREQUIRED FACTS: {json.dumps(facts)}\nANSWER: {text}",
                                  usage, 300)) or {}
    v = r.get("facts", [])
    return [bool(x) for x in v[: len(facts)]] + [False] * (len(facts) - len(v))


def grade_one(q, p, mode, usage):
    g, a = q["answer"], (p or {}).get("answer", {}) or {}
    out = {"id": q["id"], "split": q["split"], "template": q["template"], "type": g["type"]}
    abst = says_abstain(a) if p else False
    if g["type"] == "abstain":
        out["correct"] = abst
        return out
    out["false_abstain"] = abst
    if abst or not p or p.get("error"):
        out["correct"] = False
        if g["type"] == "text":
            out["fact_recall"] = 0.0
        return out
    t = g["type"]
    if t == "number":
        cands = [a["value"]] if isinstance(a.get("value"), (int, float)) else numbers_in(a.get("answer_text"))
        out["correct"] = any(num_ok(float(c), g["value"], g["unit"], g["tolerance_pct"]) for c in cands)
    elif t in ("set", "entity"):
        gold = {canon(x) for x in (g["value"] if t == "set" else [g["value"]])}
        items = a.get("items")
        pred = {canon(x) for x in items} if isinstance(items, list) else set()
        if t == "entity":
            out["correct"] = bool(pred & gold) or any(x in norm(a.get("answer_text", "")) for x in gold)
        elif not gold:
            out["correct"] = items == [] or bool(re.search(r"\b(none|no products|no orders|no invoices)\b", norm(a.get("answer_text", ""))))
            out["f1"] = 1.0 if out["correct"] else 0.0
        else:
            tp = len(pred & gold)
            prec, rec = (tp / len(pred) if pred else 0), tp / len(gold)
            out["f1"] = round(2 * prec * rec / (prec + rec), 3) if tp else 0.0
            out["correct"] = pred == gold
    elif t == "multi":
        vals = g["value"]
        if mode == "keyword":
            nums = numbers_in(a.get("answer_text"))
            out["correct"] = all(any(abs(n - v) < 0.5 for n in nums) for v in vals.values())
        else:
            r = llm.parse_json(judge_call(MULTI_SYS, f"QUESTION: {q['question']}\nCORRECT FIGURES: {json.dumps(vals)}\n"
                                          f"RULE: {g['grading']}\nANSWER: {a.get('answer_text')}", usage, 100)) or {}
            out["correct"] = bool(r.get("correct"))
    elif t == "text":
        hits = judge_facts(q["question"], g["must_include"], a, mode, usage)
        out["fact_recall"] = round(sum(hits) / len(hits), 3)
        out["correct"] = all(hits)
    return out


def outcome(r, p):
    """correct | refused | incomplete | confident_wrong  (unanswerable: correct_refusal | confident_wrong)."""
    if r["type"] == "abstain":
        return "correct_refusal" if r["correct"] else "confident_wrong"
    if r["correct"]:
        return "correct"
    if r.get("false_abstain") or not p or p.get("error"):
        return "refused"
    if r["type"] == "text" and r.get("fact_recall", 0) >= 0.5:
        return "incomplete"
    return "confident_wrong"


def evidence_recall(q, p):
    gold = set(q["evidence"])
    if not gold or not p:
        return None
    cited = {str(c).split("#")[0].strip() for c in p["answer"].get("citations") or []}
    return len(gold & cited) / len(gold)


SPLIT_ORDER = ["in_schema", "out_of_schema", "drift", "gradual_drift"]
SPLIT_LABEL = {"in_schema": "in-schema", "out_of_schema": "out-of-schema explanations", "drift": "after drift (concepts absent)",
               "gradual_drift": "after gradual drift (ontology updated once)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="dataset")
    ap.add_argument("--out", default="results")
    ap.add_argument("--ontology", default="", help="ontology file in <data>/ontology, e.g. ontology_v2.yaml")
    ap.add_argument("--judge", default="model", choices=["model", "keyword"])
    ap.add_argument("--judge-provider", default="", help="grade with another provider than the run, e.g. openai")
    ap.add_argument("--judge-model", default="")
    ap.add_argument("--tag", default="", help="suffix for output files, so a regrade does not overwrite the original")
    a = ap.parse_args()
    JUDGE.update(provider=a.judge_provider or None, model=a.judge_model or None)
    if a.ontology:
        os.environ["KESTREL_ONTOLOGY"] = a.ontology
    gold = [json.loads(l) for l in open(os.path.join(a.data, "questions", "questions.jsonl"))]
    load_aliases(a.data)
    files = sorted(f for f in os.listdir(a.out) if f.startswith("predictions_"))
    usage = llm.Usage()
    table, names, outcomes = {}, [], []
    for f in files:
        name = f[len("predictions_"):-6]
        names.append(name)
        preds = {}
        for line in open(os.path.join(a.out, f)):
            r = json.loads(line)
            preds[r["id"]] = r
        graded = []
        for q in gold:
            p = preds.get(q["id"])
            if p is None:          # grade only what was run, so a trial run gives meaningful numbers
                continue
            r = grade_one(q, p, a.judge, usage)
            r["evidence_recall"] = evidence_recall(q, p)
            r["outcome"] = outcome(r, p)
            r["cited"] = bool((p.get("answer") or {}).get("citations"))
            graded.append(r)
        with open(os.path.join(a.out, f"graded_{name}{'_' + a.tag if a.tag else ''}.jsonl"), "w") as fo:
            for r in graded:
                fo.write(json.dumps(r) + "\n")
        acc = lambda rs: f"{100 * sum(r['correct'] for r in rs) / len(rs):.1f}%" if rs else "n/a"
        ran = [preds[q["id"]] for q in gold if q["id"] in preds]
        exp = [r for r in graded if r["type"] == "text" and r["split"] == "out_of_schema"]
        abs_ = [r for r in graded if r["type"] == "abstain"]
        ans = [r for r in graded if r["type"] != "abstain"]
        er = [r["evidence_recall"] for r in graded if r["evidence_recall"] is not None]
        fr = [r["fact_recall"] for r in graded if "fact_recall" in r]
        lat = [p["latency_s"] for p in ran if p.get("latency_s")]
        cost = sum(p["usage"]["cost_usd"] for p in ran)
        oc = lambda rs, k: sum(r["outcome"] == k for r in rs)
        cw = [r for r in graded if r["outcome"] == "confident_wrong"]
        row = {}
        for sp in SPLIT_ORDER:
            rs = [r for r in graded if r["split"] == sp and r["type"] != "abstain"]
            if sp == "out_of_schema":
                rs = exp
            if rs:
                row[f"Accuracy, {SPLIT_LABEL[sp]}"] = acc(rs) + f" (n={len(rs)})"
        row.update({
            "Correct abstentions (unanswerable)": f"{oc(abs_, 'correct_refusal')}/{len(abs_)}" if abs_ else "n/a",
            "**Confident wrong answers** (answered, wrong)": f"{len(cw)}/{len(graded)} ({100 * len(cw) / len(graded):.1f}%)",
            "...of which cited evidence for the wrong answer": f"{sum(r['cited'] for r in cw)}/{len(cw)}",
            "Answerable: correct / refused / incomplete / confident wrong":
                f"{oc(ans, 'correct')} / {oc(ans, 'refused')} / {oc(ans, 'incomplete')} / {oc(ans, 'confident_wrong')}",
            "Supporting-fact recall (explanations)": f"{100 * statistics.mean(fr):.1f}%" if fr else "n/a",
            "Evidence recall (cited the right tables/docs)": f"{100 * statistics.mean(er):.1f}%" if er else "n/a",
            "Median latency per question (s)": f"{statistics.median(lat):.1f}" if lat else "n/a",
            "Cost per 1,000 questions (USD)": f"{1000 * cost / len(ran):.2f}" if ran else "n/a",
            "Questions run / errors": f"{len(ran)} / {sum(1 for p in ran if p.get('error'))}",
        })
        table[name] = row
        for sp in SPLIT_ORDER:
            rs = [r for r in graded if r["split"] == sp]
            if rs:
                outcomes.append((sp, name, {k: oc(rs, k) for k in ("correct", "correct_refusal", "refused", "incomplete", "confident_wrong")}))
    rows = list(next(iter(table.values())).keys()) if table else []
    md = ["| Metric | " + " | ".join(names) + " |", "| --- |" + " --- |" * len(names)]
    md += [f"| {m} | " + " | ".join(table[n][m] for n in names) + " |" for m in rows]
    report = "\n".join(md)
    om = ["| Split | System | Correct | Correct refusal | Refused | Incomplete | Confident wrong |", "| --- |" + " --- |" * 6]
    om += [f"| {sp} | {n} | {d['correct']} | {d['correct_refusal']} | {d['refused']} | {d['incomplete']} | {d['confident_wrong']} |"
           for sp, n, d in sorted(outcomes, key=lambda x: (SPLIT_ORDER.index(x[0]), x[1]))]
    report += "\n\nOutcomes by split:\n\n" + "\n".join(om)
    with open(os.path.join(a.out, f"report{'_' + a.tag if a.tag else ''}.md"), "w") as f:
        f.write(f"# Results\n\nModel: {llm.PROVIDER} / {llm.MODEL}. Judge: {a.judge} {JUDGE['provider'] or llm.PROVIDER}"
                f" / {JUDGE['model'] or llm.MODEL}.\n\n{report}\n")
    print(report)
    if a.judge == "model":
        print(f"\nGrading cost: ${usage.cost():.2f}")


if __name__ == "__main__":
    main()
