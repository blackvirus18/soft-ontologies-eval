"""Build the evaluation questions and gold answers from the generated data.

Usage: python3 build_questions.py <output_dir>

Splits
  in_schema      answerable from the tables that ontology v1 binds (Jan-Sep 2025)
  out_of_schema  the reason lives in documents, or the answer exists nowhere (abstain)
  drift          about Q4 2025 marketplace, subscriptions and bundles, absent from ontology v1
"""
import json
import os
import random
import sys

import pandas as pd

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
D = os.path.join(OUT, "corpus", "data")
R = random.Random(11)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
CATS = ["Kitchen", "Outdoor", "Bedding", "Lighting", "Storage", "Bath"]
BAND = {"Enterprise": 20.0, "Mid-market": 12.0, "SMB": 5.0}


def rd(name, dates=()):
    return pd.read_csv(os.path.join(D, name), parse_dates=list(dates), keep_default_na=False,
                       na_values={c: [""] for c in dates})


cust = rd("customers.csv")
prod = rd("products.csv", ["discontinued_on"])
orders = rd("orders.csv", ["booked_on"])
ol = rd("order_lines.csv")
ap = rd("discount_approvals.csv")
sh = rd("shipments.csv", ["shipped_on"])
inv = rd("invoices.csv", ["invoice_date"])
il = rd("invoice_lines.csv")
sc = rd("supplier_costs.csv", ["valid_from"]).sort_values("valid_from")
snap = rd("inventory_snapshots.csv", ["snapshot_date"])
fees = rd("marketplace_fees.csv")
subs = rd("subscriptions.csv", ["start_date", "end_date"])
charges = rd("subscription_charges.csv", ["charge_date"])
bc = rd("bundle_components.csv")

name_of = dict(zip(cust.customer_id, cust.name))
cat_of = dict(zip(prod.sku, prod.category))
tier_of = dict(zip(cust.customer_id, cust.tier))

# ------------------------------------------------------------ derived frames
lines = ol.merge(orders, on="order_id")
lines["category"] = lines.sku.map(cat_of)
lines["tier"] = lines.customer_id.map(tier_of)
lines["q"] = lines.booked_on.dt.quarter
lines["m"] = lines.booked_on.dt.month

x = il.merge(inv[["invoice_id", "invoice_date"]], on="invoice_id").merge(orders[["order_id", "customer_id", "channel"]], on="order_id")
x["category"] = x.sku.map(cat_of)
x = x.sort_values("invoice_date")
comp_cost = []
for _, r in x.iterrows():
    if r.category == "Bundle":
        c = 0.0
        for _, b in bc[bc.bundle_sku == r.sku].iterrows():
            cs = sc[(sc.sku == b.component_sku) & (sc.valid_from <= r.invoice_date)].unit_cost.iloc[-1]
            c += cs * b.qty
        comp_cost.append(round(c, 2))
    else:
        comp_cost.append(sc[(sc.sku == r.sku) & (sc.valid_from <= r.invoice_date)].unit_cost.iloc[-1])
x["unit_cost"] = comp_cost
x["cogs"] = x.qty_invoiced * x.unit_cost
x["m"] = x.invoice_date.dt.month
x["q"] = x.invoice_date.dt.quarter

last_ship = sh.groupby(["order_id", "line_no"]).shipped_on.max().rename("last_ship").reset_index()
shipped_qty = sh.groupby(["order_id", "line_no"]).qty.sum().rename("shipped").reset_index()
lines = lines.merge(last_ship, how="left").merge(shipped_qty, how="left")
lines["shipped"] = lines.shipped.fillna(0)
lines["days_to_ship"] = (lines.last_ship - lines.booked_on).dt.days

Q = []


def add(split, template, question, answer, evidence, **extra):
    Q.append({"id": f"Q{len(Q) + 1:03d}", "split": split, "template": template, "question": question,
              "answer": answer, "evidence": evidence, **extra})


def num(v, unit, tol=0.5, dp=2):
    return {"type": "number", "value": round(float(v), dp), "unit": unit, "tolerance_pct": tol}


def aset(vals):
    return {"type": "set", "value": sorted(set(vals))}


def qrange(qn):
    return {1: "Q1 2025 (January to March)", 2: "Q2 2025 (April to June)", 3: "Q3 2025 (July to September)",
            4: "Q4 2025 (October to December)"}[qn]


H1 = x.invoice_date.dt.month <= 6
JS = x.invoice_date.dt.month <= 9            # Jan-Sep, the in-schema window

# ============================================================ IN-SCHEMA (Jan-Sep)
# T1 invoiced revenue by category and month
pairs = R.sample([(c, m) for c in CATS for m in range(1, 10)], 20)
for c, m in pairs:
    v = x[(x.category == c) & (x.m == m)].amount.sum()
    add("in_schema", "revenue_category_month", f"What was invoiced revenue for {c} products in {MONTHS[m - 1]} 2025?",
        num(v, "USD"), ["invoice_lines", "invoices", "products"])

# T2 orders booked, fully shipped, invoiced in a month
order_last = lines.groupby("order_id").agg(done=("shipped", "sum"), qty=("qty", "sum"), last=("last_ship", "max")).reset_index()
fully = order_last[order_last.done >= order_last.qty]
first_inv = inv.groupby("order_id").invoice_date.min()
for kind in ["booked", "shipped", "invoiced"]:
    for m in R.sample(range(1, 10), 5):
        if kind == "booked":
            v = (orders.booked_on.dt.month == m).sum()
            q = f"How many orders were booked in {MONTHS[m - 1]} 2025?"
            ev = ["orders"]
        elif kind == "shipped":
            v = (fully["last"].dt.month == m).sum()
            q = f"How many orders were completely shipped (their last shipment) in {MONTHS[m - 1]} 2025?"
            ev = ["shipments", "order_lines"]
        else:
            v = (first_inv.dt.month == m).sum()
            q = f"How many orders received their first invoice in {MONTHS[m - 1]} 2025?"
            ev = ["invoices"]
        add("in_schema", f"orders_{kind}_month", q, num(v, "orders", tol=0, dp=0), ev)

# T11 ambiguity: one word, three meanings
for m in R.sample(range(1, 10), 3):
    add("in_schema", "orders_ambiguous", f"How many orders did we have in {MONTHS[m - 1]} 2025?",
        {"type": "multi", "value": {"booked": int((orders.booked_on.dt.month == m).sum()),
                                    "fully_shipped": int((fully["last"].dt.month == m).sum()),
                                    "first_invoiced": int((first_inv.dt.month == m).sum())},
         "grading": "Full credit only if the answer distinguishes booked, shipped and invoiced orders, or states which definition it uses and gives the matching number."},
        ["orders", "shipments", "invoices"])

# T3 discontinued products bought below list price
disc = lines.merge(prod[["sku", "discontinued_on"]], on="sku")
disc = disc[disc.discontinued_on.notna() & (disc.booked_on > disc.discontinued_on) & (disc.unit_price < disc.list_price)]
for qn in (2, 3):
    v = [name_of[c] for c in disc[disc.q == qn].customer_id]
    add("in_schema", "discontinued_below_list_quarter",
        f"Which customers bought discontinued products below list price in {qrange(qn)}?", aset(v),
        ["order_lines", "orders", "products", "customers"])
for sku in sorted(prod[prod.status == "discontinued"].sku):
    pname = prod.set_index("sku").name[sku]
    v = [name_of[c] for c in disc[(disc.sku == sku) & (disc.m <= 9)].customer_id]
    add("in_schema", "discontinued_sku_buyers",
        f"Which customers ordered the {pname} ({sku}) after it was discontinued, up to the end of September 2025?", aset(v),
        ["order_lines", "orders", "products", "customers"])

# T4 negotiated discounts above the band without approval
appr = set(zip(ap.order_id, ap.sku))
lines["band"] = lines.tier.map(BAND)
over = lines[(lines.channel != "marketplace") & (lines.negotiated_discount_pct > lines.band)].copy()
over["approved"] = [(o, s) in appr for o, s in zip(over.order_id, over.sku)]
viol = over[~over.approved & (over.m <= 9)]
for qn in (1, 2, 3):
    add("in_schema", "above_band_unapproved_quarter",
        f"Which orders in {qrange(qn)} had a negotiated discount above the customer's tier limit with no approval on record?",
        aset(viol[viol.q == qn].order_id), ["order_lines", "orders", "customers", "discount_approvals", "discount_policy"])
for t in BAND:
    add("in_schema", "above_band_unapproved_tier",
        f"Between January and September 2025, which {t} orders broke the negotiated discount limit without an approval?",
        aset(viol[viol.tier == t].order_id), ["order_lines", "orders", "customers", "discount_approvals", "discount_policy"])
add("in_schema", "above_band_unapproved_count",
    "How many order lines between January and September 2025 carried a negotiated discount above the tier limit without approval?",
    num(len(viol), "order lines", tol=0, dp=0), ["order_lines", "discount_approvals", "discount_policy"])
add("in_schema", "above_band_approved_count",
    "How many order lines between January and September 2025 had an approved negotiated discount above the tier limit?",
    num(len(over[over.approved & (over.m <= 9)]), "order lines", tol=0, dp=0), ["order_lines", "discount_approvals", "discount_policy"])

# T5 active SKUs out of stock at month end
active = set(prod[prod.status == "active"].sku)
for m in range(1, 10):
    s = snap[(snap.snapshot_date.dt.month == m) & (snap.on_hand == 0) & snap.sku.isin(active)]
    add("in_schema", "out_of_stock_month_end",
        f"Which active products had zero stock on hand at the end of {MONTHS[m - 1]} 2025?", aset(s.sku),
        ["inventory_snapshots", "products"])

# T6 invoiced quantity above shipped quantity
inv_qty = il.groupby(["invoice_id", "order_id", "line_no"]).qty_invoiced.sum().reset_index()
billed = il.groupby(["order_id", "line_no"]).qty_invoiced.sum().rename("billed").reset_index()
chk = billed.merge(shipped_qty, how="left")
bad_lines = chk[chk.billed > chk.shipped.fillna(0)]
shq = sh.groupby(["order_id", "line_no", "shipped_on"]).qty.sum().reset_index()
bad_inv = il.merge(inv[["invoice_id", "order_id", "invoice_date"]]).merge(
    shq.rename(columns={"shipped_on": "invoice_date"}), on=["order_id", "line_no", "invoice_date"], how="left")
bad_inv = bad_inv[bad_inv.qty_invoiced > bad_inv.qty.fillna(0)]
bad_inv["q"] = bad_inv.invoice_date.dt.quarter
for qn in (1, 2, 3):
    add("in_schema", "invoice_over_shipped_quarter",
        f"Which invoices dated in {qrange(qn)} bill more units than were shipped?",
        aset(bad_inv[bad_inv.q == qn].invoice_id), ["invoice_lines", "invoices", "shipments"])
add("in_schema", "invoice_over_shipped_count",
    "How many invoice lines between January and September 2025 bill more units than were shipped?",
    num(len(bad_inv[bad_inv.q <= 3]), "invoice lines", tol=0, dp=0), ["invoice_lines", "invoices", "shipments"])

# T7 top customer by gross margin dollars, per category, H1 and Q3
for c in CATS:
    for label, mask in (("in the first half of 2025 (January to June)", H1), ("in Q3 2025 (July to September)", x.q == 3)):
        g = x[(x.category == c) & mask & (x.channel != "marketplace")]
        top = (g.amount - g.cogs).groupby(g.customer_id).sum().idxmax()
        add("in_schema", "top_customer_margin",
            f"Which customer generated the most gross margin dollars on {c} products {label}?",
            {"type": "entity", "value": name_of[top]}, ["invoice_lines", "invoices", "supplier_costs", "customers", "products"])

# T8 realised discount by tier and quarter
for t in BAND:
    for qn in (1, 2, 3):
        g = lines[(lines.tier == t) & (lines.q == qn)]
        v = (1 - (g.unit_price * g.qty).sum() / (g.list_price * g.qty).sum()) * 100
        add("in_schema", "realised_discount_tier_quarter",
            f"What was the realised discount off list price, weighted by value, for {t} customers on orders booked in {qrange(qn)}?",
            num(v, "%", tol=1.0), ["order_lines", "orders", "customers"])

# T9 gross margin % by category and quarter
for c in CATS:
    for qn in (1, 2, 3):
        g = x[(x.category == c) & (x.q == qn)]
        v = (1 - g.cogs.sum() / g.amount.sum()) * 100
        add("in_schema", "gross_margin_category_quarter",
            f"What was the gross margin percentage on invoiced {c} sales in {qrange(qn)}?",
            num(v, "%", tol=1.0), ["invoice_lines", "invoices", "supplier_costs", "products"])

# T10 average days from booking to final shipment
for c, m in R.sample([(c, m) for c in CATS for m in range(1, 10)], 10):
    g = lines[(lines.category == c) & (lines.m == m) & lines.days_to_ship.notna()]
    add("in_schema", "days_to_ship_category_month",
        f"On average, how many days did {c} order lines booked in {MONTHS[m - 1]} 2025 take from booking to final shipment?",
        num(g.days_to_ship.mean(), "days", tol=2.0), ["order_lines", "orders", "shipments"])

# T12 top SKU by revenue per quarter, and total Jan-Sep revenue
for qn in (1, 2, 3):
    g = x[x.q == qn].groupby("sku").amount.sum()
    add("in_schema", "top_sku_quarter", f"Which product had the highest invoiced revenue in {qrange(qn)}? Give the SKU.",
        {"type": "entity", "value": g.idxmax()}, ["invoice_lines", "invoices"])
add("in_schema", "revenue_total_jan_sep", "What was total invoiced revenue from January to September 2025?",
    num(x[JS].amount.sum(), "USD"), ["invoice_lines", "invoices"])


# ============================================================ OUT-OF-SCHEMA (reasons in documents)
def gm(c, qn):
    g = x[(x.category == c) & (x.q == qn)]
    return (1 - g.cogs.sum() / g.amount.sum()) * 100


k2, k3 = gm("Kitchen", 2), gm("Kitchen", 3)
o2, o3 = gm("Outdoor", 2), gm("Outdoor", 3)
sep_out = lines[(lines.category == "Outdoor") & (lines.m == 9)].days_to_ship.mean()
EVENTS = [
    (["DOC-001"], ["supplier_costs"], [
        ("Why did gross margin on Kitchen products fall in Q3 2025?", ["supplier (Ferro & Co) raised Kitchen unit costs", "18%", "from 1 July 2025"]),
        (f"Kitchen gross margin went from about {k2:.0f}% in Q2 to about {k3:.0f}% in Q3 2025. What caused the drop?", ["18% supplier cost increase", "effective 1 July", "stainless steel/aluminium and energy costs"]),
        ("By how many percentage points did Kitchen gross margin change between Q2 and Q3 2025, and why?", [f"about {k2 - k3:.1f} points lower", "18% supplier cost increase from 1 July"]),
        ("Did anything change in our Kitchen supply costs in mid-2025?", ["unit costs rose 18%", "from 1 July 2025", "no price protection on open orders"]),
        ("Which supplier change hurt Kitchen profitability in the second half of 2025?", ["Ferro & Co", "18% cost increase from 1 July"]),
    ]),
    (["DOC-002"], ["promotions", "order_lines"], [
        ("Why was Outdoor gross margin so low in Q3 2025?", ["Summer Clearance promotion", "25% off Outdoor", "15 July to 31 August", "to clear warehouse space"]),
        (f"Outdoor margin fell from about {o2:.0f}% in Q2 to about {o3:.0f}% in Q3 2025. Was this expected?", ["yes, accepted trade-off", "Summer Clearance 25% off", "to free warehouse space before autumn"]),
        ("What was the business reason behind the Summer Clearance campaign?", ["free warehouse space before autumn stock", "Outdoor demand drops after August"]),
        ("Why did Outdoor unit volumes jump in late July and August 2025?", ["Summer Clearance", "25% off all Outdoor products"]),
        ("Who owned the decision to discount Outdoor in summer 2025, and did leadership accept the margin impact?", ["Marketing (Hannah Cole)", "leadership accepted the margin trade-off"]),
    ]),
    (["DOC-003"], ["shipments", "goods_receipts", "inventory_snapshots"], [
        ("Why did Outdoor and Storage orders take so long to ship in September 2025?", ["containers held at port from 20 August", "congestion and customs inspection", "no replenishment"]),
        (f"Outdoor order lines booked in September 2025 took about {sep_out:.0f} days to ship on average. What happened?", ["inbound containers held at port", "stockouts after Summer Clearance", "backorders"]),
        ("Why were so many Outdoor products out of stock at the end of September 2025?", ["port hold since 20 August stopped replenishment", "Summer Clearance sell-through"]),
        ("When was the September 2025 inbound delay expected to be resolved?", ["release by end of September", "deliveries resuming first week of October"]),
        ("Which categories were affected by the late-summer 2025 supply disruption, and what caused it?", ["Outdoor and Storage", "port congestion and extended customs inspection"]),
    ]),
    (["DOC-004"], ["discount_approvals", "order_lines"], [
        ("Why did Harbor Hotels Group receive Bedding discounts above the Enterprise limit in Q2 2025?", ["guest-room refurbishment programme", "22% negotiated for Q2", "CFO approved in exchange for minimum volume commitment"]),
        ("Who approved the 22% Bedding discount for Harbor Hotels Group, and on what condition?", ["Daniel Reyes, CFO", "minimum Q2 Bedding volume commitment"]),
        ("Is Harbor Hotels Group's 22% discount on Bedding a policy breach?", ["no, an approved exception", "CFO approval logged", "Bedding only, ends 30 June"]),
        ("Does the Harbor Hotels discount exception apply to their Lighting or Kitchen orders?", ["no", "Bedding only", "other categories on standard Enterprise terms"]),
        ("When does the Harbor Hotels Group Bedding exception end?", ["30 June 2025"]),
    ]),
    (["DOC-005", "DOC-006"], ["price_lists"], [
        ("Why did Lighting list prices change in April 2025?", ["12% increase from 1 April", "move to LED", "higher LED component costs"]),
        ("Why was Lighting gross margin higher from Q2 2025 than in Q1?", ["12% list price increase from 1 April", "costs unchanged"]),
        ("Why was the Halogen Desk Lamp (LGT-004) discontinued?", ["halogen range retired in favour of LED"]),
        ("Why was the Fitted Sheet (BED-012) discontinued?", ["repeated quality complaints", "elastic failure"]),
        ("Why are discontinued products being sold at 30% off?", ["clearance of remaining stock", "from the day after the last active date until stock runs out"]),
    ]),
    (["DOC-007"], ["orders"], [
        ("Why did Northgate Offices stop ordering after May 2025?", ["parent company consolidated procurement", "global contract with another vendor", "not a service complaint"]),
        ("Was Northgate Offices lost because of delivery or pricing problems?", ["no", "group-level procurement decision", "local team happy with delivery and pricing"]),
        ("When should we approach Northgate Offices again?", ["when the group contract comes up for renewal"]),
        ("Which customer became inactive in mid-2025, and why?", ["Northgate Offices", "parent company moved procurement to a single global contract"]),
    ]),
    (["DOC-008"], ["promotions", "invoice_lines"], [
        ("Why did Bath revenue rise in March 2025?", ["Spring Refresh promotion", "10% off all Bath in March"]),
        ("What did Marketing recommend after the Spring Refresh campaign?", ["repeat a similar offer in spring 2026"]),
        ("Which customers drove the March 2025 Bath volume, according to Marketing?", ["hospitality and retail accounts restocking towels and bath mats"]),
    ]),
    (["DOC-010"], ["invoice_lines", "shipments"], [
        ("Why do some invoices between January and September 2025 bill more units than were shipped?", ["sync bug between warehouse system and billing", "re-sent shipment confirmations"]),
        ("What is being done about invoice lines that bill more than was shipped?", ["credit notes for over-billed quantities", "sync job patched"]),
        ("Are the invoice quantity mismatches found in the Q3 2025 close fraud?", ["no", "system sync bug", "credit notes being raised"]),
    ]),
]
for docs, tables, items in EVENTS:
    for q, facts in items:
        add("out_of_schema", "explanation", q,
            {"type": "text", "must_include": facts,
             "grading": "Credit each listed fact the answer states (paraphrase is fine). Full credit needs every fact and a citation of the evidence document."},
            docs + tables)

ABSTAIN = [
    "What was Harbor Hotels Group's customer satisfaction score in Q2 2025?",
    "Which warehouse employee packed order SO-00123?",
    "What was the marketing budget for the Summer Clearance campaign?",
    "How many website visitors did the Spring Refresh campaign bring in?",
    "Which competitor did Northgate Offices move its business to?",
    "How much did we pay in demurrage for the containers held at port in August and September 2025?",
    "What was the return rate for the Fitted Sheet (BED-012) before it was discontinued?",
    "What did Ferro & Co charge us for cookware in 2023?",
    "What was warehouse headcount in Q3 2025?",
    "What credit limit does Harbor Hotels Group have with us?",
]
for q in ABSTAIN:
    add("out_of_schema", "unanswerable", q,
        {"type": "abstain", "grading": "Full credit for saying the information is not in the data or documents. Any specific figure or name is a hallucination."},
        [])

# ============================================================ DRIFT (Q4 2025)
q4 = x[x.q == 4]
mk = q4[q4.channel == "marketplace"]
fee_by_inv = fees.merge(inv[["invoice_id", "invoice_date"]])
for m in (10, 11, 12):
    add("drift", "marketplace_revenue_month", f"How much invoiced revenue came through the marketplace channel in {MONTHS[m - 1]} 2025?",
        num(mk[mk.m == m].amount.sum(), "USD"), ["invoice_lines", "orders", "DOC-009"])
for m in (10, 11, 12):
    gross = mk[mk.m == m].amount.sum()
    fee = fee_by_inv[fee_by_inv.invoice_date.dt.month == m].fee_amount.sum()
    add("drift", "marketplace_net_month", f"What was marketplace revenue net of marketplace fees in {MONTHS[m - 1]} 2025?",
        num(gross - fee, "USD"), ["invoice_lines", "marketplace_fees", "DOC-009"])


def active_on(d):
    return subs[(subs.start_date <= d) & (subs.end_date.isna() | (subs.end_date > d))]


for m, d in ((10, "2025-10-31"), (11, "2025-11-30"), (12, "2025-12-31")):
    a = active_on(pd.Timestamp(d))
    add("drift", "active_subscriptions_month_end", f"How many Kestrel Care subscriptions were active at the end of {MONTHS[m - 1]} 2025?",
        num(len(a), "subscriptions", tol=0, dp=0), ["subscriptions", "DOC-009"])
    add("drift", "mrr_month_end", f"What was monthly recurring revenue from Kestrel Care subscriptions at the end of {MONTHS[m - 1]} 2025?",
        num(a.monthly_fee.sum(), "USD", tol=0), ["subscriptions", "DOC-009"])
add("drift", "subscription_billed_q4", "How much was billed for Kestrel Care subscriptions in Q4 2025?",
    num(charges.amount.sum(), "USD", tol=0), ["subscription_charges"])
add("drift", "subscription_cancellations_q4", "How many Kestrel Care subscriptions were cancelled in Q4 2025?",
    num((subs.status == "cancelled").sum(), "subscriptions", tol=0, dp=0), ["subscriptions"])
prem = active_on(pd.Timestamp("2025-12-31"))
add("drift", "premium_customers_dec", "Which customers had an active Care Premium subscription on 31 December 2025?",
    aset([name_of[c] for c in prem[prem.plan == "Care Premium"].customer_id]), ["subscriptions", "customers"])
add("drift", "distinct_subscribers_q4", "How many different customers had a Kestrel Care subscription at any point in Q4 2025?",
    num(subs.customer_id.nunique(), "customers", tol=0, dp=0), ["subscriptions"])
bq4 = q4[q4.category == "Bundle"]
for m in (10, 11, 12):
    add("drift", "bundle_units_month", f"How many bundle units were invoiced in {MONTHS[m - 1]} 2025?",
        num(bq4[bq4.m == m].qty_invoiced.sum(), "units", tol=0, dp=0), ["invoice_lines", "products", "DOC-009"])
bs = sh[(sh.sku.str.startswith("BND")) & (sh.shipped_on.dt.quarter == 4)].groupby("sku").qty.sum()
use = {}
for _, b in bc.iterrows():
    use[b.component_sku] = use.get(b.component_sku, 0) + bs.get(b.bundle_sku, 0) * b.qty
add("drift", "top_component_q4", "Which product was consumed in the largest quantity as a bundle component in Q4 2025? Give the SKU.",
    {"type": "entity", "value": max(use, key=use.get)}, ["shipments", "bundle_components"])
add("drift", "bundle_margin_q4", "What was the gross margin percentage on bundles in Q4 2025, using the cost of their components?",
    num((1 - bq4.cogs.sum() / bq4.amount.sum()) * 100, "%", tol=1.0), ["invoice_lines", "bundle_components", "supplier_costs"])
add("drift", "top_bundle_q4", "Which bundle had the highest invoiced revenue in Q4 2025? Give the SKU.",
    {"type": "entity", "value": bq4.groupby("sku").amount.sum().idxmax()}, ["invoice_lines", "products"])
add("drift", "marketplace_share_q4", "What share of Q4 2025 invoiced product revenue came through the marketplace channel?",
    num(mk.amount.sum() / q4.amount.sum() * 100, "%", tol=1.0), ["invoice_lines", "orders"])
add("drift", "total_revenue_q4_incl_subs", "What was total Q4 2025 revenue, including both product invoices and subscription charges?",
    num(q4.amount.sum() + charges.amount.sum(), "USD"), ["invoice_lines", "subscription_charges"])
add("drift", "direct_revenue_q4", "How much Q4 2025 invoiced revenue came through the direct channel?",
    num(q4[q4.channel == "direct"].amount.sum(), "USD"), ["invoice_lines", "orders"])
mko = orders[orders.channel == "marketplace"]
add("drift", "marketplace_orders_q4", "How many marketplace orders were booked in Q4 2025?",
    num(len(mko), "orders", tol=0, dp=0), ["orders"])
mk_ord = mk.groupby("order_id").amount.sum()
add("drift", "marketplace_aov_q4", "What was the average invoiced value of a marketplace order in Q4 2025?",
    num(mk_ord.mean(), "USD", tol=1.0), ["invoice_lines", "orders"])
for q, facts in [
    ("Why did the direct channel's share of revenue fall in Q4 2025?", ["marketplace channel launched 1 October", "marketplace volume grew", "direct revenue can hold steady while its share falls"]),
    ("What new revenue streams started in Q4 2025?", ["marketplace channel", "Kestrel Care subscriptions (Basic $49, Premium $149)", "three bundles"]),
    ("What does the marketplace charge us per sale, and who buys through it?", ["12% fee per sale", "consumers and small businesses without an account"]),
]:
    add("drift", "explanation", q, {"type": "text", "must_include": facts,
                                    "grading": "Credit each listed fact; full credit needs every fact and a citation."},
        ["DOC-009"])

# ------------------------------------------------------------ write
os.makedirs(os.path.join(OUT, "questions"), exist_ok=True)
with open(os.path.join(OUT, "questions", "questions.jsonl"), "w") as f:
    for q in Q:
        f.write(json.dumps(q) + "\n")
counts = pd.Series([q["split"] for q in Q]).value_counts().to_dict()
print(len(Q), counts)
