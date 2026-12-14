"""Synthetic enterprise dataset for the Soft Ontologies evaluation.

Fictional company: Kestrel Home Goods, a home-goods distributor selling to
hotels, retailers and offices. Calendar year 2025, USD.

Usage: python3 generate.py <output_dir>

Everything is deterministic (seed 42). The structured data lives in
corpus/data/*.csv; planted events are explained only in corpus/docs/*.md.
"""
import csv
import datetime as dt
import os
import random
import sys
from collections import defaultdict

SEED = 42
R = random.Random(SEED)
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
DATA = os.path.join(OUT, "corpus", "data")
os.makedirs(DATA, exist_ok=True)

START, END = dt.date(2025, 1, 1), dt.date(2025, 12, 31)
DRIFT = dt.date(2025, 10, 1)          # ontology v1 frozen on 2025-09-30
PORT_DELAY = (dt.date(2025, 8, 20), dt.date(2025, 9, 30))
NORTHGATE_LAST = dt.date(2025, 5, 31)


def days(a, b):
    d = a
    while d <= b:
        yield d
        d += dt.timedelta(days=1)


def write(name, rows, fields):
    with open(os.path.join(DATA, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


# ---------------------------------------------------------------- customers
FIRST = ["Harbor", "Northgate", "Summit", "Bluewater", "Cedar", "Ironwood", "Maple",
         "Riverstone", "Oakridge", "Silverline", "Pinecrest", "Lakeside", "Brightway",
         "Copperfield", "Granite", "Westbrook", "Highland", "Meadowview", "Stonebridge",
         "Clearview", "Elmhurst", "Foxglove", "Redwood", "Sandpiper", "Wildflower",
         "Kingsley", "Larkspur", "Marlowe", "Hawthorne", "Ashbury"]
SUFFIX = {"Hospitality": ["Hotels Group", "Resorts", "Hospitality", "Inns"],
          "Retail": ["Retail", "Home Stores", "Living", "Interiors"],
          "Corporate": ["Offices", "Workspace Co", "Facilities"],
          "Reseller": ["Trading", "Supply", "Online"]}
REGIONS = ["North America", "Europe", "APAC", "Middle East"]
TIERS = ["Enterprise"] * 10 + ["Mid-market"] * 20 + ["SMB"] * 30
BAND = {"Enterprise": 20.0, "Mid-market": 12.0, "SMB": 5.0}
RATE = {"Enterprise": 0.25, "Mid-market": 0.12, "SMB": 0.06}

customers, used = [], set()
fixed = {0: ("Harbor Hotels Group", "Hospitality"), 10: ("Northgate Offices", "Corporate")}
for i, tier in enumerate(TIERS):
    if i in fixed:
        name, seg = fixed[i]
    else:
        while True:
            seg = R.choice(list(SUFFIX))
            name = f"{R.choice(FIRST)} {R.choice(SUFFIX[seg])}"
            if name not in used and not name.startswith(("Harbor", "Northgate")):
                break
    used.add(name)
    customers.append({"customer_id": f"C{i + 1:03d}", "name": name, "tier": tier,
                      "segment": seg, "region": R.choice(REGIONS),
                      "channel": "distributor" if R.random() < 0.3 else "direct"})
HARBOR, NORTHGATE = "C001", "C011"

# ---------------------------------------------------------------- products
CATS = {
    "Kitchen": ("KIT", (15, 180), ["Chef's Knife", "Saucepan", "Cutting Board", "Mixing Bowl Set", "Kettle", "Frying Pan", "Utensil Set", "Spice Rack", "Colander", "Baking Tray", "Cookware Set", "Food Container Set", "Dutch Oven"]),
    "Outdoor": ("OUT", (20, 400), ["Patio Chair", "Garden Hose", "Planter", "Parasol", "Lounger", "Fire Pit", "Outdoor Rug", "Hammock", "Bistro Table", "Solar Lantern", "Garden Bench", "Cushion Set", "BBQ Cover"]),
    "Bedding": ("BED", (25, 220), ["Duvet Cover", "Pillow", "Sheet Set", "Comforter", "Mattress Topper", "Throw Blanket", "Quilt", "Pillowcase Pair", "Bed Skirt", "Weighted Blanket", "Bedspread", "Fitted Sheet", "Duvet Insert"]),
    "Lighting": ("LGT", (15, 300), ["Floor Lamp", "Table Lamp", "Pendant Light", "Halogen Desk Lamp", "Wall Sconce", "Desk Lamp", "Ceiling Light", "String Lights", "Night Light", "Chandelier", "Reading Light", "Smart Bulb Pack", "Lantern"]),
    "Storage": ("STO", (20, 350), ["Shelf Unit", "Storage Bin", "Drawer Organizer", "Shoe Rack", "Wardrobe", "Basket Set", "Under-bed Box", "Coat Rack", "Pantry Organizer", "Bookcase", "Cube Storage", "Garment Bag", "Toy Chest"]),
    "Bath": ("BTH", (10, 150), ["Towel Set", "Bath Mat", "Shower Curtain", "Bathrobe", "Soap Dispenser", "Toilet Brush Set", "Bath Caddy", "Towel Rail", "Mirror Cabinet", "Laundry Hamper", "Hand Towel Pair", "Shower Caddy", "Bath Sheet"]),
}
DISCONTINUED = {"LGT-004": dt.date(2025, 3, 31), "BTH-013": dt.date(2025, 4, 30),
                "OUT-007": dt.date(2025, 5, 31), "KIT-011": dt.date(2025, 6, 30),
                "BED-012": dt.date(2025, 7, 31), "STO-009": dt.date(2025, 8, 31)}

products, base_price, base_cost, cat_of = [], {}, {}, {}
for cat, (pre, (lo, hi), nouns) in CATS.items():
    for i, noun in enumerate(nouns, 1):
        sku = f"{pre}-{i:03d}"
        price = round(R.uniform(lo, hi)) - 0.01
        base_price[sku] = price
        base_cost[sku] = round(price * R.uniform(0.45, 0.62), 2)
        cat_of[sku] = cat
        products.append({"sku": sku, "name": noun, "category": cat,
                         "status": "discontinued" if sku in DISCONTINUED else "active",
                         "discontinued_on": DISCONTINUED.get(sku, ""), "launched_on": "2024-01-01"})

# Q4 bundles: new product type, cost derived from components (not in ontology v1)
BUNDLES = {"BND-001": ("Kitchen Starter Bundle", {"KIT-001": 1, "KIT-005": 1, "KIT-012": 1}),
           "BND-002": ("Guest Room Bundle", {"BED-001": 1, "BED-002": 2, "BTH-001": 1}),
           "BND-003": ("Patio Evening Bundle", {"OUT-001": 2, "LGT-010": 1})}
bundle_rows = []
for b, (name, comps) in BUNDLES.items():
    base_price[b] = round(0.85 * sum(base_price[s] * q for s, q in comps.items()), 2)
    cat_of[b] = "Bundle"
    products.append({"sku": b, "name": name, "category": "Bundle", "status": "active",
                     "discontinued_on": "", "launched_on": DRIFT})
    for s, q in comps.items():
        bundle_rows.append({"bundle_sku": b, "component_sku": s, "qty": q})

# ---------------------------------------------------------------- price lists and costs
LIGHTING_RISE = dt.date(2025, 4, 1)
KITCHEN_COST_RISE = dt.date(2025, 7, 1)
price_lists = []
for sku, p in base_price.items():
    if cat_of[sku] == "Lighting":
        price_lists.append({"price_list_id": "PL-2025-A", "sku": sku, "list_price": p, "valid_from": START, "valid_to": LIGHTING_RISE - dt.timedelta(days=1)})
        price_lists.append({"price_list_id": "PL-2025-B", "sku": sku, "list_price": round(p * 1.12, 2), "valid_from": LIGHTING_RISE, "valid_to": END})
    elif cat_of[sku] == "Bundle":
        price_lists.append({"price_list_id": "PL-2025-Q4", "sku": sku, "list_price": p, "valid_from": DRIFT, "valid_to": END})
    else:
        price_lists.append({"price_list_id": "PL-2025-A", "sku": sku, "list_price": p, "valid_from": START, "valid_to": END})


def list_price(sku, d):
    for r in price_lists:
        if r["sku"] == sku and r["valid_from"] <= d <= r["valid_to"]:
            return r["list_price"]
    raise KeyError((sku, d))


supplier_costs = []
for sku, c in base_cost.items():
    supplier_costs.append({"sku": sku, "unit_cost": c, "valid_from": START})
    if cat_of[sku] == "Kitchen":
        supplier_costs.append({"sku": sku, "unit_cost": round(c * 1.18, 2), "valid_from": KITCHEN_COST_RISE})


def unit_cost(sku, d):
    if sku in BUNDLES:
        return round(sum(unit_cost(s, d) * q for s, q in BUNDLES[sku][1].items()), 2)
    best = None
    for r in supplier_costs:
        if r["sku"] == sku and r["valid_from"] <= d:
            best = r["unit_cost"]
    return best


# ---------------------------------------------------------------- promotions
promotions = [
    {"promo_id": "PRM-01", "name": "Spring Refresh", "scope_type": "category", "scope": "Bath", "discount_pct": 10, "start": dt.date(2025, 3, 1), "end": dt.date(2025, 3, 31), "owner_team": "Marketing", "lift": 3.0},
    {"promo_id": "PRM-02", "name": "Summer Clearance", "scope_type": "category", "scope": "Outdoor", "discount_pct": 25, "start": dt.date(2025, 7, 15), "end": dt.date(2025, 8, 31), "owner_team": "Marketing", "lift": 2.2},
    {"promo_id": "PRM-03", "name": "Autumn Home Event", "scope_type": "category", "scope": "Bedding", "discount_pct": 15, "start": dt.date(2025, 10, 1), "end": dt.date(2025, 10, 31), "owner_team": "Marketing", "lift": 1.6},
]
for i, (sku, d) in enumerate(sorted(DISCONTINUED.items(), key=lambda x: x[1]), 4):
    promotions.append({"promo_id": f"PRM-{i:02d}", "name": f"Clearance: {sku}", "scope_type": "sku", "scope": sku, "discount_pct": 30, "start": d + dt.timedelta(days=1), "end": END, "owner_team": "Merchandising", "lift": 1.5})


def promo_for(sku, d):
    for p in promotions:
        if p["start"] <= d <= p["end"] and ((p["scope_type"] == "category" and p["scope"] == cat_of[sku]) or (p["scope_type"] == "sku" and p["scope"] == sku)):
            return p
    return None


def cat_weight(cat, d):
    w = 1.0
    if cat == "Outdoor":
        w *= 1.6 if 5 <= d.month <= 8 else 0.7
    for p in promotions:
        if p["scope_type"] == "category" and p["scope"] == cat and p["start"] <= d <= p["end"]:
            w *= p["lift"]
    return w


# ---------------------------------------------------------------- simulation
target = {s: R.randint(70, 160) for s in base_price if s not in BUNDLES}
on_hand = dict(target)
receipts, orders, lines, approvals, shipments = [], [], [], [], []
backlog = []      # [eligible_date, order_id, line_no, sku, remaining]
oid = 0
marketplace = {"customer_id": "MKT", "name": "Marketplace buyers", "tier": "", "segment": "Marketplace", "region": "Global", "channel": "marketplace"}


def available_skus(d):
    out = []
    for s in base_price:
        if s in BUNDLES:
            if d >= DRIFT:
                out.append(s)
        elif s in DISCONTINUED:
            if d <= DISCONTINUED[s] or on_hand[s] > 0:
                out.append(s)
        else:
            out.append(s)
    return out


def bundle_avail(b):
    return min(on_hand[s] // q for s, q in BUNDLES[b][1].items())


def receive(d):
    # bi-weekly receipts on Mondays, replenishing to target plus open backlog
    if d.weekday() != 0 or ((d - dt.date(2025, 1, 6)).days // 7) % 2:
        return
    need = defaultdict(int)
    for e in backlog:
        if e[3] in BUNDLES:
            for s, q in BUNDLES[e[3]][1].items():
                need[s] += e[4] * q
        else:
            need[e[3]] += e[4]
    for s in target:
        if s in DISCONTINUED and d > DISCONTINUED[s]:
            continue
        if PORT_DELAY[0] <= d <= PORT_DELAY[1] and cat_of[s] in ("Outdoor", "Storage"):
            continue
        q = max(0, target[s] + need[s] - on_hand[s])
        if q:
            on_hand[s] += q
            receipts.append({"receipt_id": f"RC{len(receipts) + 1:05d}", "sku": s, "qty": q, "received_on": d})
    # last-time buy one week before discontinuation
    for s, last in DISCONTINUED.items():
        if d <= last < d + dt.timedelta(days=7):
            on_hand[s] += 120
            receipts.append({"receipt_id": f"RC{len(receipts) + 1:05d}", "sku": s, "qty": 120, "received_on": d, "note": "last-time buy"})


def book(d, cust, channel):
    global oid
    oid += 1
    order_id = f"SO-{oid:05d}"
    tier = cust["tier"] or "SMB"
    n = R.randint(1, 2) if channel == "marketplace" else R.randint(1, 5)
    skus = available_skus(d)
    picked = set()
    for ln in range(1, n + 1):
        if cust["customer_id"] == HARBOR and dt.date(2025, 4, 1) <= d <= dt.date(2025, 6, 30) and ln == 1:
            pool = [s for s in skus if cat_of[s] == "Bedding" and s not in picked]
        else:
            weights = [cat_weight(cat_of[s], d) * (1.5 if promo_for(s, d) and s in DISCONTINUED else 1) * (2.5 if s in BUNDLES else 1) for s in skus]
            pool = R.choices(skus, weights=weights, k=1)
        sku = R.choice(pool)
        if sku in picked:
            continue
        picked.add(sku)
        qty = {"Enterprise": R.randint(5, 60), "Mid-market": R.randint(3, 30), "SMB": R.randint(1, 12)}[tier]
        if channel == "marketplace" or sku in BUNDLES:
            qty = R.randint(1, 4) if channel == "marketplace" else R.randint(1, 10)
        lp = list_price(sku, d)
        promo = promo_for(sku, d)
        if channel == "marketplace":
            neg = 0.0
        else:
            neg = round(R.uniform(*{"Enterprise": (4, 17), "Mid-market": (1, 10), "SMB": (0, 4)}[tier]) * 2) / 2
        approver = None
        if cust["customer_id"] == HARBOR and cat_of[sku] == "Bedding" and dt.date(2025, 4, 1) <= d <= dt.date(2025, 6, 30):
            neg, approver = 22.0, "CFO"
        elif channel != "marketplace" and d < DRIFT and R.random() < 0.012:
            neg = BAND[tier] + R.choice([1, 1.5, 2, 3, 4, 5, 6])
            if R.random() < 0.55:
                approver = "Sales Director"
        promo_pct = promo["discount_pct"] if promo else 0
        price = round(lp * (1 - promo_pct / 100) * (1 - neg / 100), 2)
        lines.append({"order_id": order_id, "line_no": ln, "sku": sku, "qty": qty, "list_price": lp,
                      "promo_id": promo["promo_id"] if promo else "", "promo_discount_pct": promo_pct,
                      "negotiated_discount_pct": neg, "unit_price": price})
        if approver:
            approvals.append({"approval_id": f"AP{len(approvals) + 1:04d}", "order_id": order_id, "sku": sku,
                              "approved_discount_pct": neg, "approver_role": approver,
                              "approved_on": d})
        backlog.append([d + dt.timedelta(days=R.randint(1, 3)), order_id, ln, sku, qty])
    orders.append({"order_id": order_id, "customer_id": cust["customer_id"], "booked_on": d,
                   "channel": channel, "sales_rep": "" if channel == "marketplace" else f"REP-{(int(cust['customer_id'][1:]) % 8) + 1:02d}"})


def fulfil(d):
    for e in backlog:
        if e[0] > d or e[4] == 0:
            continue
        sku = e[3]
        avail = bundle_avail(sku) if sku in BUNDLES else on_hand[sku]
        q = min(avail, e[4])
        if q <= 0:
            continue
        if sku in BUNDLES:
            for s, k in BUNDLES[sku][1].items():
                on_hand[s] -= q * k
        else:
            on_hand[sku] -= q
        e[4] -= q
        shipments.append({"shipment_id": f"SH{len(shipments) + 1:06d}", "order_id": e[1], "line_no": e[2], "sku": sku, "qty": q, "shipped_on": d})
    backlog[:] = [e for e in backlog if e[4] > 0]


snapshots = []
for d in days(START, END):
    receive(d)
    season = 1.2 if d.month >= 10 else 1.0
    if d.weekday() < 6:
        for c in customers:
            if c["customer_id"] == NORTHGATE and d > NORTHGATE_LAST:
                continue
            if R.random() < RATE[c["tier"]] * season:
                book(d, c, c["channel"])
        if d >= DRIFT:
            for _ in range(R.choice([3, 4, 5, 6, 7, 8])):
                book(d, marketplace, "marketplace")
    fulfil(d)
    if (d + dt.timedelta(days=1)).day == 1:
        bo = defaultdict(int)
        for e in backlog:
            bo[e[3]] += e[4]
        for s in target:
            snapshots.append({"snapshot_date": d, "sku": s, "on_hand": on_hand[s], "backordered_qty": bo[s]})
    assert all(v >= 0 for v in on_hand.values())

# ---------------------------------------------------------------- invoices (one per order per shipment day)
inv_lines, invoices = [], []
price_of = {(l["order_id"], l["line_no"]): l["unit_price"] for l in lines}
groups = defaultdict(list)
for s in shipments:
    groups[(s["order_id"], s["shipped_on"])].append(s)
for (order_id, d), shs in sorted(groups.items(), key=lambda x: (x[0][1], x[0][0])):
    inv = f"INV-{len(invoices) + 1:06d}"
    invoices.append({"invoice_id": inv, "order_id": order_id, "invoice_date": d})
    for s in shs:
        p = price_of[(order_id, s["line_no"])]
        inv_lines.append({"invoice_id": inv, "order_id": order_id, "line_no": s["line_no"], "sku": s["sku"],
                          "qty_invoiced": s["qty"], "unit_price": p, "amount": round(s["qty"] * p, 2)})

# planted control breaches: invoiced quantity above shipped quantity (Jan-Sep)
inv_date = {i["invoice_id"]: i["invoice_date"] for i in invoices}
cands = [l for l in inv_lines if inv_date[l["invoice_id"]] < DRIFT and l["sku"] not in BUNDLES]
breaches = []
for l in R.sample(cands, 6):
    extra = R.randint(1, 5)
    l["qty_invoiced"] += extra
    l["amount"] = round(l["qty_invoiced"] * l["unit_price"], 2)
    breaches.append(l["invoice_id"])

# ---------------------------------------------------------------- Q4 drift tables
order_channel = {o["order_id"]: o["channel"] for o in orders}
fees = []
for l in inv_lines:
    if order_channel[l["order_id"]] == "marketplace":
        fees.append({"invoice_id": l["invoice_id"], "order_id": l["order_id"], "line_no": l["line_no"],
                     "fee_pct": 12.0, "fee_amount": round(l["amount"] * 0.12, 2)})

# Kestrel Care, Q4 2025. Three monthly plans launch on 1 October and are modelled in ontology v2.
# The product team then ships six variants. The table grows columns; the ontology does not.
SR = random.Random(2025)
BASE = {"Care Basic": 49.0, "Care Plus": 99.0, "Care Premium": 149.0}
subs, charges = [], []
pool = [c for c in customers if c["customer_id"] != NORTHGATE]
apac = [c for c in pool if c["region"] == "APAC"]


def day_between(a, b):
    return a + dt.timedelta(days=SR.randint(0, (b - a).days))


def new_sub(cust, plan, price, start, **kw):
    s = {"subscription_id": f"SUB-{len(subs) + 1:03d}", "customer_id": cust["customer_id"], "plan": plan, "price": price,
         "billing_period": "monthly", "seats": "", "region_price": "", "trial_end_date": "", "promo_discount_pct": "",
         "promo_until": "", "paused_from": "", "start_date": start, "end_date": "", "status": "active"}
    s.update(kw)
    subs.append(s)
    return s


# base monthly plans from 1 October
for plan, n in (("Care Basic", 7), ("Care Plus", 6), ("Care Premium", 5)):
    for _ in range(n):
        new_sub(SR.choice(pool), plan, BASE[plan], day_between(DRIFT, dt.date(2025, 12, 20)))
# V1 annual Premium, from 20 October: price is per year
for _ in range(8):
    new_sub(SR.choice(pool), "Care Premium", 1490.0, day_between(dt.date(2025, 10, 20), dt.date(2025, 12, 20)), billing_period="annual")
# V2 30-day free trial on Basic, from 27 October: status stays 'active' during the trial
for _ in range(10):
    st = day_between(dt.date(2025, 10, 27), dt.date(2025, 12, 28))
    new_sub(SR.choice(pool), "Care Basic", 49.0, st, trial_end_date=st + dt.timedelta(days=30))
# V4 team pack, from 10 November: price is per seat
for _ in range(6):
    new_sub(SR.choice(pool), "Care Team", 39.0, day_between(dt.date(2025, 11, 10), dt.date(2025, 12, 15)), seats=SR.randint(5, 20))
# V5 regional price for APAC customers on Basic, from 17 November (fits the ontology: a control)
for _ in range(6):
    new_sub(SR.choice(apac), "Care Basic", 39.0, day_between(dt.date(2025, 11, 17), dt.date(2025, 12, 20)), region_price="APAC")
# V6 Care Plus at 50% off for the first 3 months, from 1 December
for _ in range(7):
    st = day_between(dt.date(2025, 12, 1), dt.date(2025, 12, 22))
    new_sub(SR.choice(pool), "Care Plus", 99.0, st, promo_discount_pct=50, promo_until=st + dt.timedelta(days=90))
# V3 pause, from 3 November: some monthly subscriptions started before 20 November are paused
monthly_early = [s for s in subs if s["billing_period"] == "monthly" and s["plan"] in BASE and not s["trial_end_date"]
                 and not s["promo_until"] and s["start_date"] < dt.date(2025, 11, 20)]
for s in SR.sample(monthly_early, 5):
    s["paused_from"] = day_between(max(s["start_date"] + dt.timedelta(days=20), dt.date(2025, 11, 3)), dt.date(2025, 12, 20))
    s["status"] = "paused"
# cancellations among the remaining early monthly subscriptions
for s in SR.sample([s for s in monthly_early if not s["paused_from"]], 4):
    s["end_date"] = s["start_date"] + dt.timedelta(days=SR.randint(35, 60))
    if s["end_date"] <= END:
        s["status"] = "cancelled"
    else:
        s["end_date"] = ""


def add_month(m, anchor):
    y, mo = (m.year, m.month + 1) if m.month < 12 else (m.year + 1, 1)
    try:
        return dt.date(y, mo, anchor)
    except ValueError:
        return dt.date(y, mo, 28)


for s in subs:
    stop = min([d for d in (s["end_date"], s["paused_from"]) if d] + [END + dt.timedelta(days=1)])
    if s["billing_period"] == "annual":
        charges.append({"charge_id": "", "subscription_id": s["subscription_id"], "charge_date": s["start_date"], "amount": s["price"]})
        continue
    m = s["trial_end_date"] or s["start_date"]
    anchor = m.day
    while m < stop:
        amt = s["price"] * (s["seats"] or 1)
        if s["promo_until"] and m < s["promo_until"]:
            amt *= 1 - s["promo_discount_pct"] / 100
        charges.append({"charge_id": "", "subscription_id": s["subscription_id"], "charge_date": m, "amount": round(amt, 2)})
        m = add_month(m, anchor)
charges.sort(key=lambda c: (c["charge_date"], c["subscription_id"]))
for i, c in enumerate(charges, 1):
    c["charge_id"] = f"CH-{i:05d}"

# ---------------------------------------------------------------- write
write("customers.csv", customers + [marketplace], ["customer_id", "name", "tier", "segment", "region", "channel"])
write("products.csv", products, ["sku", "name", "category", "status", "discontinued_on", "launched_on"])
write("bundle_components.csv", bundle_rows, ["bundle_sku", "component_sku", "qty"])
write("price_lists.csv", price_lists, ["price_list_id", "sku", "list_price", "valid_from", "valid_to"])
write("supplier_costs.csv", supplier_costs, ["sku", "unit_cost", "valid_from"])
write("discount_policy.csv", [{"tier": t, "max_negotiated_discount_pct": b, "note": "Promotion discounts are exempt; negotiated discount above the band needs an approval record."} for t, b in BAND.items()], ["tier", "max_negotiated_discount_pct", "note"])
write("promotions.csv", promotions, ["promo_id", "name", "scope_type", "scope", "discount_pct", "start", "end", "owner_team"])
write("orders.csv", orders, ["order_id", "customer_id", "booked_on", "channel", "sales_rep"])
write("order_lines.csv", lines, ["order_id", "line_no", "sku", "qty", "list_price", "promo_id", "promo_discount_pct", "negotiated_discount_pct", "unit_price"])
write("discount_approvals.csv", approvals, ["approval_id", "order_id", "sku", "approved_discount_pct", "approver_role", "approved_on"])
write("shipments.csv", shipments, ["shipment_id", "order_id", "line_no", "sku", "qty", "shipped_on"])
write("invoices.csv", invoices, ["invoice_id", "order_id", "invoice_date"])
write("invoice_lines.csv", inv_lines, ["invoice_id", "order_id", "line_no", "sku", "qty_invoiced", "unit_price", "amount"])
write("goods_receipts.csv", receipts, ["receipt_id", "sku", "qty", "received_on", "note"])
write("inventory_snapshots.csv", snapshots, ["snapshot_date", "sku", "on_hand", "backordered_qty"])
write("marketplace_fees.csv", fees, ["invoice_id", "order_id", "line_no", "fee_pct", "fee_amount"])
write("subscriptions.csv", subs, ["subscription_id", "customer_id", "plan", "price", "start_date", "end_date", "status",
                                  "billing_period", "seats", "region_price", "trial_end_date", "promo_discount_pct", "promo_until", "paused_from"])
write("subscription_charges.csv", charges, ["charge_id", "subscription_id", "charge_date", "amount"])

# planted facts the question builder and the validator need (kept out of the corpus)
os.makedirs(os.path.join(OUT, "answer_key"), exist_ok=True)
with open(os.path.join(OUT, "answer_key", "planted.csv"), "w") as f:
    f.write("kind,value\n")
    for b in breaches:
        f.write(f"invoice_qty_breach,{b}\n")
print(f"orders={len(orders)} lines={len(lines)} shipments={len(shipments)} invoices={len(invoices)} "
      f"approvals={len(approvals)} subs={len(subs)} marketplace_fee_rows={len(fees)}")
