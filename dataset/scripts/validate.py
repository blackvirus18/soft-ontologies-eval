"""Integrity checks for the Kestrel Home Goods evaluation dataset.

Usage: python3 validate.py <output_dir>
Exits non-zero if any check fails. Some gold answers are recomputed here with
plain Python (no pandas) as an independent cross-check.
"""
import csv
import json
import os
import sys
from collections import defaultdict

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
D = os.path.join(OUT, "corpus", "data")
fails = []


def rows(name):
    with open(os.path.join(D, name)) as f:
        return list(csv.DictReader(f))


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


prod = {r["sku"]: r for r in rows("products.csv")}
lines = {(r["order_id"], r["line_no"]): r for r in rows("order_lines.csv")}
orders = {r["order_id"]: r for r in rows("orders.csv")}
ship = rows("shipments.csv")
il = rows("invoice_lines.csv")
inv_date = {r["invoice_id"]: r["invoice_date"] for r in rows("invoices.csv")}
snap = rows("inventory_snapshots.csv")
costs = defaultdict(list)
for r in rows("supplier_costs.csv"):
    costs[r["sku"]].append((r["valid_from"], float(r["unit_cost"])))
bundles = defaultdict(list)
for r in rows("bundle_components.csv"):
    bundles[r["bundle_sku"]].append((r["component_sku"], int(r["qty"])))

# ---- structural constraints
check(all(int(r["on_hand"]) >= 0 for r in snap), "C2: stock on hand is never negative")
shipped = defaultdict(int)
for r in ship:
    shipped[(r["order_id"], r["line_no"])] += int(r["qty"])
check(all(q <= int(lines[k]["qty"]) for k, q in shipped.items()), "no line ships more than was ordered")
bad = 0
for r in lines.values():
    exp = float(r["list_price"]) * (1 - float(r["promo_discount_pct"]) / 100) * (1 - float(r["negotiated_discount_pct"]) / 100)
    bad += abs(exp - float(r["unit_price"])) > 0.011
check(bad == 0, "C4: every unit price equals list x (1-promo) x (1-negotiated)")
billed = defaultdict(int)
for r in il:
    billed[(r["order_id"], r["line_no"])] += int(r["qty_invoiced"])
over = {k for k, q in billed.items() if q > shipped[k]}
planted = [r["value"] for r in csv.DictReader(open(os.path.join(OUT, "answer_key", "planted.csv"))) if r["kind"] == "invoice_qty_breach"]
check(len(over) == len(planted) == 6, f"C3: exactly the 6 planted invoice-over-shipment breaches exist (found {len(over)})")
check(all(o["customer_id"] != "C011" or o["booked_on"] <= "2025-05-31" for o in orders.values()), "Northgate Offices has no orders after May")
check(all(o["channel"] != "marketplace" or o["booked_on"] >= "2025-10-01" for o in orders.values()), "marketplace orders only from 1 October")

# ---- questions file
Q = [json.loads(l) for l in open(os.path.join(OUT, "questions", "questions.jsonl"))]
check(len({q["id"] for q in Q}) == len(Q), f"{len(Q)} questions with unique ids")
docs = {f[:-3] for f in os.listdir(os.path.join(OUT, "corpus", "docs"))}
tables = {f[:-4] for f in os.listdir(D)}
missing = [(q["id"], e) for q in Q for e in q["evidence"] if e not in docs and e not in tables]
check(not missing, f"every evidence item exists in the corpus {missing[:3]}")
v1 = {"customers", "products", "price_lists", "supplier_costs", "promotions", "orders", "order_lines",
      "discount_approvals", "shipments", "invoices", "invoice_lines", "goods_receipts", "inventory_snapshots", "discount_policy"}
leak = [q["id"] for q in Q if q["split"] == "in_schema" and not set(q["evidence"]) <= v1]
check(not leak, "in-schema questions use only tables bound in ontology v1")
check(all(not q["evidence"] for q in Q if q["answer"]["type"] == "abstain"), "abstain questions have no evidence")
corpus_text = " ".join(open(os.path.join(OUT, "corpus", "docs", f"{d}.md")).read().lower() for d in docs)
for word in ["demurrage", "headcount", "credit limit", "satisfaction", "website visitors", "return rate", "budget"]:
    check(word not in corpus_text, f"no document answers an abstain question ('{word}' absent)")

# ---- independent recomputation of selected gold answers
def cost(sku, day):
    if sku in bundles:
        return sum(cost(s, day) * q for s, q in bundles[sku])
    return [c for d, c in sorted(costs[sku]) if d <= day][-1]


rev = defaultdict(float)
gm = defaultdict(lambda: [0.0, 0.0])
for r in il:
    day = inv_date[r["invoice_id"]]
    cat, m = prod[r["sku"]]["category"], int(day[5:7])
    rev[(cat, m)] += float(r["amount"])
    q = (m - 1) // 3 + 1
    gm[(cat, q)][0] += float(r["amount"])
    gm[(cat, q)][1] += int(r["qty_invoiced"]) * cost(r["sku"], day)
months = ["January", "February", "March", "April", "May", "June", "July", "August", "September"]
cats = ["Kitchen", "Outdoor", "Bedding", "Lighting", "Storage", "Bath"]
n_rev = n_gm = n_oos = 0
for q in Q:
    a = q["answer"]
    if q["template"] == "revenue_category_month":
        cat = next(c for c in cats if f" {c} " in q["question"])
        m = next(i + 1 for i, mm in enumerate(months) if mm in q["question"])
        n_rev += abs(rev[(cat, m)] - a["value"]) < 0.02
    if q["template"] == "gross_margin_category_quarter":
        cat = next(c for c in cats if f" {c} " in q["question"])
        qn = int(q["question"].split(" Q")[1][0])
        r_, c_ = gm[(cat, qn)]
        n_gm += abs((1 - c_ / r_) * 100 - a["value"]) < 0.01
    if q["template"] == "out_of_stock_month_end":
        m = next(i + 1 for i, mm in enumerate(months) if mm in q["question"])
        s = sorted(r["sku"] for r in snap if int(r["snapshot_date"][5:7]) == m and r["on_hand"] == "0" and prod[r["sku"]]["status"] == "active")
        n_oos += s == a["value"]
check(n_rev == 20, f"revenue answers recomputed independently ({n_rev}/20 match)")
check(n_gm == 18, f"gross margin answers recomputed independently ({n_gm}/18 match)")
check(n_oos == 9, f"stock-out answers recomputed independently ({n_oos}/9 match)")

print(f"\n{len(fails)} failed" if fails else "\nall checks passed")
sys.exit(1 if fails else 0)
