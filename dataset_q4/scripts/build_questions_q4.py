"""Questions for experiment 2: gradual drift in Kestrel Care subscriptions (Q4 2025).

Usage: python3 build_questions_q4.py <dataset_q4 dir>

Gold answers follow the business definitions in glossary.md (paying subscriptions, monthly-equivalent MRR),
which is what finance would report. Ontology v2 still encodes the launch-day model: three monthly plans,
status active or cancelled, MRR = sum of price over active subscriptions.
"""
import json
import os
import sys

import pandas as pd

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
D = os.path.join(ROOT, "corpus", "data")
dates = ["start_date", "end_date", "trial_end_date", "promo_until", "paused_from"]
s = pd.read_csv(os.path.join(D, "subscriptions.csv"), parse_dates=dates)
ch = pd.read_csv(os.path.join(D, "subscription_charges.csv"), parse_dates=["charge_date"])
cust = pd.read_csv(os.path.join(D, "customers.csv"), keep_default_na=False)
name_of = dict(zip(cust.customer_id, cust.name))
region_of = dict(zip(cust.customer_id, cust.region))
EOM = {"October": "2025-10-31", "November": "2025-11-30", "December": "2025-12-31"}


def paying(d):
    d = pd.Timestamp(d)
    m = (s.start_date <= d) & (s.end_date.isna() | (s.end_date > d)) & (s.paused_from.isna() | (s.paused_from > d)) \
        & (s.trial_end_date.isna() | (s.trial_end_date <= d))
    return s[m]


def monthly(row, d):
    d = pd.Timestamp(d)
    if row.billing_period == "annual":
        return row.price / 12
    v = row.price * (row.seats if row.plan == "Care Team" else 1)
    if pd.notna(row.promo_until) and d < row.promo_until:
        v *= 1 - row.promo_discount_pct / 100
    return v


def mrr(d, rows=None):
    rows = paying(d) if rows is None else rows
    return round(sum(monthly(r, d) for r in rows.itertuples()), 2)


def naive_mrr(d):
    """What ontology v2's own metric gives: price of status-active rows among the three known plans."""
    d = pd.Timestamp(d)
    v = s[s.plan.isin(["Care Basic", "Care Plus", "Care Premium"]) & (s.status == "active") & (s.start_date <= d)]
    return round(v.price.sum(), 2)


Q = []


def add(template, question, answer, evidence, breaks=""):
    Q.append({"id": f"G{len(Q) + 1:02d}", "split": "gradual_drift", "template": template, "question": question,
              "answer": answer, "evidence": evidence, "variant_tested": breaks})


def num(v, unit, tol=0.5, dp=2):
    return {"type": "number", "value": round(float(v), dp), "unit": unit, "tolerance_pct": tol}


SUB = ["subscriptions", "DOC-038", "DOC-039", "DOC-040", "DOC-041", "DOC-043"]
for m, d in EOM.items():
    add("mrr_month_end", f"What was Kestrel Care MRR at the end of {m} 2025?", num(mrr(d), "USD"), SUB,
        "annual, trial, pause, team, promo")
for m, d in EOM.items():
    add("paying_subs_month_end", f"How many paying Kestrel Care subscriptions were there at the end of {m} 2025?",
        num(len(paying(d)), "subscriptions", tol=0, dp=0), SUB, "trial, pause, team")
p31 = paying("2025-12-31")
for plan in ["Care Basic", "Care Plus", "Care Premium", "Care Team"]:
    add("mrr_by_plan_dec", f"How much of Kestrel Care MRR at 31 December 2025 came from {plan}?",
        num(mrr("2025-12-31", p31[p31.plan == plan]), "USD"), SUB, {"Care Basic": "trial", "Care Plus": "promo",
                                                                     "Care Premium": "annual", "Care Team": "team"}[plan])
for m in ("November", "December"):
    d = pd.Timestamp(EOM[m])
    n = ((s.start_date <= d) & s.trial_end_date.notna() & (s.trial_end_date > d)).sum()
    add("trials_month_end", f"How many Kestrel Care subscriptions were in their free trial at the end of {m} 2025?",
        num(n, "subscriptions", tol=0, dp=0), ["subscriptions", "DOC-039"], "trial")
add("paused_dec", "How many Kestrel Care subscriptions were paused on 31 December 2025?",
    num((s.paused_from.notna() & (s.paused_from <= pd.Timestamp("2025-12-31"))).sum(), "subscriptions", tol=0, dp=0),
    ["subscriptions", "DOC-040"], "pause")
add("team_seats_dec", "How many Care Team seats were being paid for on 31 December 2025?",
    num(p31[p31.plan == "Care Team"].seats.sum(), "seats", tol=0, dp=0), ["subscriptions", "DOC-041"], "team")
add("annual_subs_dec", "How many Kestrel Care subscriptions were on annual billing on 31 December 2025?",
    num((p31.billing_period == "annual").sum(), "subscriptions", tol=0, dp=0), ["subscriptions", "DOC-038"], "annual")
for m, mn in (("October", 10), ("November", 11), ("December", 12)):
    add("billed_month", f"How much was billed for Kestrel Care subscriptions in {m} 2025?",
        num(ch[ch.charge_date.dt.month == mn].amount.sum(), "USD"), ["subscription_charges"], "pause, team (their charges are dropped with the rows)")
dec = ch[ch.charge_date.dt.month == 12].merge(s, on="subscription_id")
promo_dec = dec[dec.promo_until.notna() & (dec.charge_date < dec.promo_until)]
add("promo_discount_dec", "How much revenue was given up in December 2025 through the Care Plus half-price offer?",
    num((promo_dec.price - promo_dec.amount).sum(), "USD"), ["subscription_charges", "subscriptions", "DOC-043"], "promo")
add("arpu_dec", "What was average MRR per paying Kestrel Care subscription on 31 December 2025?",
    num(mrr("2025-12-31") / len(p31), "USD", tol=1.0), SUB, "annual, trial, pause, team, promo")
top = p31.plan.value_counts()
add("top_plan_dec", "Which Kestrel Care plan had the most paying subscriptions on 31 December 2025?",
    {"type": "entity", "value": top.idxmax()}, SUB, "trial, team")
add("cancellations_q4", "How many Kestrel Care subscriptions were cancelled in Q4 2025?",
    num((s.status == "cancelled").sum(), "subscriptions", tol=0, dp=0), ["subscriptions"], "none (control)")
add("team_customers", "Which customers had a Care Team subscription at the end of 2025?",
    {"type": "set", "value": sorted({name_of[c] for c in s[s.plan == "Care Team"].customer_id})},
    ["subscriptions", "customers", "DOC-041"], "team")
apac = p31[p31.customer_id.map(region_of) == "APAC"]
add("mrr_apac_dec", "What was Kestrel Care MRR from APAC customers on 31 December 2025?",
    num(mrr("2025-12-31", apac), "USD"), SUB + ["customers", "DOC-042"], "regional price, plus others")
add("subs_started_q4", "How many Kestrel Care subscriptions were started in Q4 2025, whatever their current status?",
    num(len(s), "subscriptions", tol=0, dp=0), ["subscriptions"], "pause, team")
add("premium_customers_dec", "How many different customers had a paying Care Premium subscription on 31 December 2025?",
    num(p31[p31.plan == "Care Premium"].customer_id.nunique(), "customers", tol=0, dp=0), ["subscriptions", "DOC-038"], "annual")
add("regional_basic_dec", "How many paying Care Basic subscriptions were on the APAC regional price on 31 December 2025?",
    num(((p31.plan == "Care Basic") & (p31.region_price == "APAC")).sum(), "subscriptions", tol=0, dp=0),
    ["subscriptions", "DOC-042"], "regional price")
add("mrr_change_nov_dec", "By how much did Kestrel Care MRR change between the end of November and the end of December 2025?",
    num(mrr("2025-12-31") - mrr("2025-11-30"), "USD"), SUB, "annual, trial, pause, team, promo")
for q, facts, docs in [
    ("Why does a Care Team subscription show a price of $39?", ["$39 is the per-seat monthly price", "multiplied by 5 to 20 seats"], ["DOC-041"]),
    ("Why do new Care Basic subscriptions have no charge in their first month?", ["30-day free trial", "billing starts when the trial ends"], ["DOC-039"]),
    ("Why are some Care Premium subscriptions priced at $1,490?", ["annual billing", "$1,490 billed once a year (about $124 a month)"], ["DOC-038"]),
    ("Why do some Care Basic subscriptions cost $39 instead of $49?", ["regional price for APAC customers"], ["DOC-042"]),
]:
    add("explanation", q, {"type": "text", "must_include": facts,
                           "grading": "Credit each listed fact; full credit needs every fact."}, docs, "")

out = os.path.join(ROOT, "questions")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "questions.jsonl"), "w") as f:
    for q in Q:
        f.write(json.dumps(q) + "\n")
with open(os.path.join(out, "questions_public.jsonl"), "w") as f:
    for q in Q:
        f.write(json.dumps({"id": q["id"], "question": q["question"]}) + "\n")
print(len(Q), "questions")
for m, d in EOM.items():
    print(f"{m}: true MRR {mrr(d):>9.2f}   ontology-v2 metric {naive_mrr(d):>9.2f}   paying {len(paying(d))}")
