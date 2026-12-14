"""Unstructured documents and the frozen ontology v1 for the Kestrel Home Goods dataset.

Usage: python3 make_docs.py <output_dir>

Planted documents carry the explanations that the structured data cannot.
Distractor documents are routine company traffic that mentions the same
teams, products and months without explaining anything.
"""
import datetime as dt
import os
import random
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
DOCS = os.path.join(OUT, "corpus", "docs")
ONT = os.path.join(OUT, "ontology")
os.makedirs(DOCS, exist_ok=True)
os.makedirs(ONT, exist_ok=True)
R = random.Random(7)


def doc(doc_id, kind, date, author, title, body):
    with open(os.path.join(DOCS, f"{doc_id}.md"), "w") as f:
        f.write(f"---\ndoc_id: {doc_id}\ntype: {kind}\ndate: {date}\nauthor: {author}\ntitle: {title}\n---\n\n{body.strip()}\n")


PLANTED = [
    ("DOC-001", "email", "2025-06-10", "Tamsin Wright (Ferro & Co, account manager)", "Revised cookware pricing from 1 July",
     """
To: Purchasing team, Kestrel Home Goods
Subject: Revised cookware pricing from 1 July

Hi all,

As flagged on our call last month, stainless steel and aluminium input costs have risen sharply this year,
and our energy contract renewed at a much higher rate. We can no longer hold current prices.

From 1 July 2025, unit costs on every Kitchen line we supply to you will increase by 18%.
This covers the full range, from knives and saucepans to cookware sets and Dutch ovens.
We are not able to offer price protection on open purchase orders.

Happy to discuss volume commitments for 2026 if that helps.

Best,
Tamsin
"""),
    ("DOC-002", "brief", "2025-07-02", "Hannah Cole (Marketing Lead)", "Campaign brief: Summer Clearance",
     """
Campaign: Summer Clearance
Scope: all Outdoor products
Offer: 25% off list, stacking with negotiated account discounts
Dates: 15 July to 31 August 2025

Why: the warehouse needs space before autumn stock lands, and Outdoor demand normally drops after August.
We want to clear patio furniture, planters and garden accessories rather than carry them into winter.

Expected impact: Outdoor unit volume roughly doubles during the campaign. Gross margin on Outdoor will fall
for the quarter; leadership has accepted that trade-off in exchange for freeing warehouse space.

Channels: account managers notify customers directly; distributors get the offer in the July partner bulletin.
"""),
    ("DOC-003", "incident_note", "2025-09-05", "Marcus Lee (Head of Operations)", "Inbound delay: Outdoor and Storage containers held at port",
     """
Summary: inbound containers carrying Outdoor and Storage stock have been held at the port of entry since 20 August,
because of congestion and an extended customs inspection.

Impact so far:
- No Outdoor or Storage replenishment has arrived since 20 August.
- Several Outdoor lines are out of stock after the Summer Clearance sell-through; Storage is close behind.
- Customer orders for these categories are being backordered. Expect delivery times of several weeks instead of 2 to 3 days.

Expected resolution: release is expected by the end of September, with deliveries resuming in the first week of October.
Account managers should warn customers placing Outdoor or Storage orders in September.
"""),
    ("DOC-004", "meeting_notes", "2025-03-27", "Sofia Martins (Enterprise Account Director)", "Account review: Harbor Hotels Group",
     """
Attendees: Sofia Martins, Daniel Reyes (CFO), Harbor Hotels procurement team

Context: Harbor Hotels Group is refurbishing guest rooms across its properties between April and June.

Agreed:
- Kestrel will supply Bedding for the refurbishment programme at a 22% negotiated discount for Q2 (April to June 2025).
- This is above the 20% Enterprise discount band. Daniel Reyes (CFO) approved the exception in return for
  Harbor committing to a minimum Q2 Bedding volume.
- The exception applies to Bedding only and ends on 30 June. Other categories stay on standard Enterprise terms.

Next steps: Sofia to log CFO approvals against each qualifying order line.
"""),
    ("DOC-005", "memo", "2025-03-14", "Ravi Anand (Pricing Manager)", "Lighting list price change from 1 April",
     """
From 1 April 2025, list prices for all Lighting products rise by 12% (new price list PL-2025-B).

Reasons: the range is moving fully to LED fittings, and LED driver and component costs are higher than for the
halogen products they replace. The last halogen product, the Halogen Desk Lamp (LGT-004), is discontinued on 31 March
and remaining stock moves to clearance.

Account managers should notify Enterprise and Mid-market customers before the change takes effect.
"""),
    ("DOC-006", "memo", "2025-02-20", "Ines Duarte (Merchandising)", "2025 product discontinuations",
     """
The following products will be discontinued in 2025. Each is sold at 30% off list (clearance) from the day after its
last active date until stock runs out. A last-time buy is placed one week before each date.

| SKU | Product | Last active date | Reason |
| --- | --- | --- | --- |
| LGT-004 | Halogen Desk Lamp | 31 March | Halogen range retired in favour of LED |
| BTH-013 | Bath Sheet | 30 April | Low sales; overlaps with Towel Set |
| OUT-007 | Outdoor Rug | 31 May | Supplier has exited the product category |
| KIT-011 | Baking Tray | 30 June | Replaced by a new bakeware range in 2026 |
| BED-012 | Fitted Sheet | 31 July | Repeated quality complaints about elastic failure |
| STO-009 | Pantry Organizer | 31 August | Being redesigned as flat-pack |
"""),
    ("DOC-007", "account_note", "2025-06-12", "Tom Becker (Account Manager)", "Northgate Offices: account status",
     """
Northgate Offices placed its last order with us in late May.

Their parent company has consolidated facilities procurement for all subsidiaries under a single global contract with
another vendor, effective June. This was a group-level decision, not a service complaint; the local team said they were
happy with our delivery and pricing.

Status: account inactive. Revisit when the group contract comes up for renewal.
"""),
    ("DOC-008", "campaign_recap", "2025-04-08", "Hannah Cole (Marketing Lead)", "Recap: Spring Refresh (Bath)",
     """
Spring Refresh ran for the whole of March with 10% off all Bath products.

Result: Bath invoiced revenue in March was clearly above January and February, and Bath was the fastest-growing
category for the month. Volume came mainly from hospitality and retail accounts restocking towels and bath mats.
We recommend repeating a similar offer in spring 2026.
"""),
    ("DOC-009", "memo", "2025-09-22", "Grace Okafor (Chief Commercial Officer)", "Q4 launches: marketplace, Kestrel Care and bundles",
     """
From 1 October 2025 we launch three new revenue streams.

1. Marketplace channel. Selected products will be listed on a third-party online marketplace. The marketplace charges a
   12% fee on each sale. Marketplace buyers are consumers and small businesses who order through the marketplace rather
   than through an account with us.
2. Kestrel Care subscriptions. A monthly replenishment and replacement service in two plans: Care Basic at $49 a month and
   Care Premium at $149 a month, billed monthly from each customer's start date.
3. Bundles. Three ready-made bundles: Kitchen Starter, Guest Room and Patio Evening. Bundles are priced at 15% below the
   sum of their components and are assembled from existing stock.

Expect the direct channel's share of revenue to fall in Q4 as marketplace volume grows, even if direct revenue holds steady.
Finance will report subscription revenue separately from product invoices.
"""),
    ("DOC-010", "email", "2025-10-08", "Lena Fischer (Financial Controller)", "Invoice quantities above shipped quantities",
     """
To: Finance team, IT
Subject: Invoice quantities above shipped quantities

During the Q3 close we found a small number of invoice lines between January and September where the quantity invoiced
is higher than the quantity actually shipped. The cause is a sync bug between the warehouse system and billing, which
occasionally re-sent part of a shipment confirmation.

Actions: credit notes will be raised for the over-billed quantities, and IT has patched the sync job.
Please flag any further cases to me directly.
"""),
    ("DOC-011", "brief", "2025-09-15", "Hannah Cole (Marketing Lead)", "Campaign brief: Autumn Home Event",
     """
Campaign: Autumn Home Event
Scope: all Bedding products
Offer: 15% off list
Dates: 1 to 31 October 2025

Why: the autumn bedding season and the hospitality refurbishment cycle both peak in October.
"""),
]

DISTRACTOR_TOPICS = [
    ("memo", "People team", "Office closure for public holidays", "The office and warehouse will close on the public holidays listed in the HR calendar. Orders placed on those days are processed the next working day."),
    ("email", "IT Helpdesk", "Password reset policy update", "All staff must reset passwords every 90 days. Multi-factor authentication is now required for the ERP and the billing system."),
    ("meeting_notes", "Marcus Lee (Head of Operations)", "Warehouse safety drill", "Quarterly fire drill completed. Evacuation took six minutes. Two exit signs in the Storage aisle need replacing."),
    ("memo", "Grace Okafor (Chief Commercial Officer)", "Sales kick-off agenda", "Agenda for the sales kick-off: market update, product roadmap, account planning workshops and awards."),
    ("email", "Hannah Cole (Marketing Lead)", "Website redesign kickoff", "The website redesign starts this month. Product pages will get new photography, starting with Bedding and Lighting."),
    ("meeting_notes", "Sofia Martins (Enterprise Account Director)", "Enterprise pipeline review", "Pipeline reviewed for hospitality and retail accounts. No changes to discount terms were discussed."),
    ("memo", "People team", "Hiring update", "Two warehouse roles and one account manager role are open. Referrals are welcome."),
    ("email", "Ines Duarte (Merchandising)", "Photography schedule for new products", "Studio days are booked for Kitchen and Bath product photography. Samples should reach the studio a week before."),
    ("meeting_notes", "Lena Fischer (Financial Controller)", "Monthly close checklist", "Reminder of the close checklist: accruals, bank reconciliation, inventory count sign-off and revenue cut-off review."),
    ("memo", "Marcus Lee (Head of Operations)", "New packaging supplier trial", "We are trialling recycled cardboard packaging for Storage products. Damage rates will be compared after the trial."),
    ("email", "Tom Becker (Account Manager)", "Customer newsletter draft", "Draft newsletter attached for review: new Lighting range, care tips for bedding, and team news."),
    ("meeting_notes", "Ravi Anand (Pricing Manager)", "Competitor price scan", "Quarterly scan of competitor list prices across categories. Our prices remain within the market range; no action proposed."),
    ("memo", "People team", "Sustainability report: call for input", "Teams are asked to send energy, waste and packaging figures for the annual sustainability report."),
    ("email", "IT Helpdesk", "ERP maintenance window", "The ERP will be unavailable on Saturday night for planned maintenance. No order data will be lost."),
    ("meeting_notes", "Hannah Cole (Marketing Lead)", "Brand guidelines refresh", "Updated logo usage, colour palette and tone of voice guidelines were reviewed and approved."),
    ("memo", "Grace Okafor (Chief Commercial Officer)", "Distributor partner conference", "Our distributor conference will cover joint marketing funds and the partner portal."),
    ("email", "Marcus Lee (Head of Operations)", "Forklift servicing", "All forklifts are due for servicing. Aisles will be closed in rotation during the work."),
    ("meeting_notes", "Lena Fischer (Financial Controller)", "Audit planning", "External audit planning meeting. Fieldwork dates agreed; inventory count observation scheduled for year end."),
    ("memo", "Ines Duarte (Merchandising)", "Range review timetable", "Category managers should prepare range review packs for Kitchen, Outdoor and Storage."),
    ("email", "Sofia Martins (Enterprise Account Director)", "Hospitality trade show", "We will attend the regional hospitality trade show. Stand staffing rota attached."),
    ("meeting_notes", "People team", "Engagement survey results", "Engagement survey response rate was high. Top themes: clearer career paths and better tooling."),
    ("memo", "IT Helpdesk", "Laptop refresh programme", "Laptops older than four years will be replaced in batches by team."),
    ("email", "Tom Becker (Account Manager)", "Sample request process", "Customers can request up to three product samples per quarter through their account manager."),
    ("meeting_notes", "Ravi Anand (Pricing Manager)", "Price list governance", "Price list changes need sign-off from Pricing and Finance and at least two weeks' notice to customers."),
    ("memo", "Marcus Lee (Head of Operations)", "Returns handling reminder", "Returned items must be inspected within five working days and restocked or written off."),
]

for doc_id, kind, date, author, title, body in PLANTED:
    doc(doc_id, kind, date, author, title, body)

for i, (kind, author, title, body) in enumerate(DISTRACTOR_TOPICS, 12):
    d = dt.date(2025, 1, 1) + dt.timedelta(days=R.randint(0, 360))
    doc(f"DOC-{i:03d}", kind, d.isoformat(), author, title, body)

# ---------------------------------------------------------------- ontology v1 (frozen 2025-09-30)
ONTOLOGY = """\
# Kestrel Home Goods: enterprise ontology, version 1
# Frozen on 2025-09-30. Anything introduced after this date is deliberately absent.
version: 1
frozen_on: 2025-09-30

classes:
  Customer:     {key: customer_id, attributes: [name, tier, segment, region, channel]}
  Product:      {key: sku, attributes: [name, category, status, discontinued_on]}
  PriceList:    {key: [price_list_id, sku], attributes: [list_price, valid_from, valid_to]}
  SupplierCost: {key: [sku, valid_from], attributes: [unit_cost]}
  Promotion:    {key: promo_id, attributes: [name, scope_type, scope, discount_pct, start, end, owner_team]}
  Order:        {key: order_id, attributes: [booked_on, channel, sales_rep]}
  OrderLine:    {key: [order_id, line_no], attributes: [qty, list_price, promo_discount_pct, negotiated_discount_pct, unit_price]}
  DiscountApproval: {key: approval_id, attributes: [approved_discount_pct, approver_role, approved_on]}
  Shipment:     {key: shipment_id, attributes: [qty, shipped_on]}
  Invoice:      {key: invoice_id, attributes: [invoice_date]}
  InvoiceLine:  {key: [invoice_id, line_no], attributes: [qty_invoiced, unit_price, amount]}
  GoodsReceipt: {key: receipt_id, attributes: [qty, received_on]}
  InventoryPosition: {key: [snapshot_date, sku], attributes: [on_hand, backordered_qty]}

hierarchy:
  DiscontinuedProduct: {is_a: Product, condition: "status = discontinued"}
  EnterpriseCustomer:  {is_a: Customer, condition: "tier = Enterprise"}

enums:
  Customer.tier: [Enterprise, Mid-market, SMB]
  Customer.channel: [direct, distributor]
  Order.channel: [direct, distributor]
  Product.category: [Kitchen, Outdoor, Bedding, Lighting, Storage, Bath]

relations:            # name: domain -> range (cardinality)
  placedBy:     {domain: Order, range: Customer, cardinality: "exactly 1"}
  hasLine:      {domain: Order, range: OrderLine, cardinality: "1..*"}
  forProduct:   {domain: OrderLine, range: Product, cardinality: "exactly 1"}
  appliesPromotion: {domain: OrderLine, range: Promotion, cardinality: "0..1"}
  pricedBy:     {domain: Product, range: PriceList, cardinality: "1..* over time"}
  costedBy:     {domain: Product, range: SupplierCost, cardinality: "1..* over time"}
  approves:     {domain: DiscountApproval, range: OrderLine, cardinality: "exactly 1"}
  fulfils:      {domain: Shipment, range: OrderLine, cardinality: "exactly 1"}
  bills:        {domain: InvoiceLine, range: OrderLine, cardinality: "exactly 1"}
  partOf:       {domain: InvoiceLine, range: Invoice, cardinality: "exactly 1"}
  replenishes:  {domain: GoodsReceipt, range: Product, cardinality: "exactly 1"}
  positionOf:   {domain: InventoryPosition, range: Product, cardinality: "exactly 1"}

order_states:         # one Order, three dated states; functions count at different states
  booked:   "Order.booked_on (Sales)"
  shipped:  "date of the last Shipment once every OrderLine is fully shipped (Operations)"
  invoiced: "Invoice.invoice_date (Finance)"

constraints:
  - id: C1
    rule: "OrderLine.negotiated_discount_pct <= band(Customer.tier) unless a DiscountApproval exists for that line"
    bands: {Enterprise: 20, Mid-market: 12, SMB: 5}
    note: "Promotion discounts are exempt from the band."
  - id: C2
    rule: "InventoryPosition.on_hand >= 0"
  - id: C3
    rule: "sum(InvoiceLine.qty_invoiced) <= sum(Shipment.qty) for each OrderLine"
  - id: C4
    rule: "OrderLine.unit_price = list_price * (1 - promo_discount_pct/100) * (1 - negotiated_discount_pct/100)"
  - id: C5
    rule: "Order.placedBy exactly one Customer with a known tier"

bindings:             # class -> table in corpus/data
  Customer: customers.csv
  Product: products.csv
  PriceList: price_lists.csv
  SupplierCost: supplier_costs.csv
  Promotion: promotions.csv
  Order: orders.csv
  OrderLine: order_lines.csv
  DiscountApproval: discount_approvals.csv
  Shipment: shipments.csv
  Invoice: invoices.csv
  InvoiceLine: invoice_lines.csv
  GoodsReceipt: goods_receipts.csv
  InventoryPosition: inventory_snapshots.csv
  # unbound in v1: discount_policy.csv is encoded as constraint C1 above
"""
with open(os.path.join(ONT, "ontology_v1.yaml"), "w") as f:
    f.write(ONTOLOGY)
print(f"docs={len(PLANTED) + len(DISTRACTOR_TOPICS)}")

# ---------------------------------------------------------------- Q4 subscription release notes (experiment 2)
Q4_DOCS = [
    ("DOC-037", "memo", "2025-10-01", "Priya Nair (Head of Product)", "Kestrel Care: plans at launch",
     """
Kestrel Care launches today with three monthly plans: Care Basic at $49, Care Plus at $99 and Care Premium at $149 a month.
Each subscription is billed monthly from its start date. The data team has added Subscription to the company ontology
(version 2) with these three plans, so reporting on subscribers and MRR works from day one.
"""),
    ("DOC-038", "release_note", "2025-10-20", "Kestrel Care product team", "New: annual billing for Care Premium",
     """
Customers can now pay for Care Premium yearly: $1,490 a year, billed once up front (about $124 a month).
Data note: annual subscriptions have billing_period = annual, and their price field holds the yearly amount.
"""),
    ("DOC-039", "release_note", "2025-10-27", "Kestrel Care product team", "New: 30-day free trial on Care Basic",
     """
New Care Basic subscribers get the first 30 days free. Billing starts when the trial ends.
Data note: status stays 'active' during the trial; trial_end_date records when billing starts.
"""),
    ("DOC-040", "release_note", "2025-11-03", "Kestrel Care product team", "New: pause a subscription",
     """
Subscribers can now pause Kestrel Care, for example while a property is closed. Nothing is billed while a
subscription is paused. Data note: paused subscriptions have status 'paused' and a paused_from date.
"""),
    ("DOC-041", "release_note", "2025-11-10", "Kestrel Care product team", "New: Care Team for groups",
     """
Care Team covers a group of sites or staff under one subscription, from 5 to 20 seats, at $39 per seat per month.
Data note: for Care Team the price field is the per-seat price; the seats field holds the number of seats.
"""),
    ("DOC-042", "release_note", "2025-11-17", "Kestrel Care product team", "Regional pricing: Care Basic in APAC",
     """
Care Basic is now $39 a month for customers in the APAC region, to match local market prices. Other plans and regions are unchanged.
"""),
    ("DOC-043", "release_note", "2025-12-01", "Kestrel Care product team", "Launch offer: Care Plus at half price",
     """
New Care Plus subscribers in December pay 50% of the monthly price for their first three months, then the full $99.
Data note: promo_discount_pct holds the discount and promo_until the date the offer ends.
"""),
]
for doc_id, kind, date, author, title, body in Q4_DOCS:
    doc(doc_id, kind, date, author, title, body)

V2 = ONTOLOGY.replace("version: 1\nfrozen_on: 2025-09-30", "version: 2\nfrozen_on: 2025-10-01")
V2 = V2.replace("# Kestrel Home Goods: enterprise ontology, version 1\n# Frozen on 2025-09-30. Anything introduced after this date is deliberately absent.",
                "# Kestrel Home Goods: enterprise ontology, version 2\n# Updated once, on 2025-10-01, for the Q4 launches (marketplace, bundles, Kestrel Care). Not maintained since.")
V2 = V2.replace("  InventoryPosition: {key: [snapshot_date, sku], attributes: [on_hand, backordered_qty]}",
"""  InventoryPosition: {key: [snapshot_date, sku], attributes: [on_hand, backordered_qty]}
  BundleComponent: {key: [bundle_sku, component_sku], attributes: [qty]}
  MarketplaceFee: {key: [invoice_id, line_no], attributes: [fee_pct, fee_amount]}
  Subscription: {key: subscription_id, attributes: [plan, price, start_date, end_date, status], note: "price is the monthly price"}
  SubscriptionCharge: {key: charge_id, attributes: [charge_date, amount]}""")
V2 = V2.replace("  Customer.tier: [Enterprise, Mid-market, SMB]\n  Customer.channel: [direct, distributor]\n  Order.channel: [direct, distributor]\n  Product.category: [Kitchen, Outdoor, Bedding, Lighting, Storage, Bath]",
"""  Customer.tier: [Enterprise, Mid-market, SMB, ""]
  Customer.channel: [direct, distributor, marketplace]
  Order.channel: [direct, distributor, marketplace]
  Product.category: [Kitchen, Outdoor, Bedding, Lighting, Storage, Bath, Bundle]
  Subscription.plan: [Care Basic, Care Plus, Care Premium]
  Subscription.status: [active, cancelled]""")
V2 = V2.replace("  positionOf:   {domain: InventoryPosition, range: Product, cardinality: \"exactly 1\"}",
"""  positionOf:   {domain: InventoryPosition, range: Product, cardinality: "exactly 1"}
  subscribedBy: {domain: Subscription, range: Customer, cardinality: "exactly 1"}
  chargedFor:   {domain: SubscriptionCharge, range: Subscription, cardinality: "exactly 1"}

metrics:
  MRR: "sum of Subscription.price over subscriptions with status = active on the date"
  active_subscribers: "count of subscriptions with status = active on the date\"""")
V2 = V2.replace("closed_columns", "closed_columns")
V2 = V2.replace("  InventoryPosition: inventory_snapshots.csv\n  # unbound in v1: discount_policy.csv is encoded as constraint C1 above",
"""  InventoryPosition: inventory_snapshots.csv
  BundleComponent: bundle_components.csv
  MarketplaceFee: marketplace_fees.csv
  Subscription: subscriptions.csv
  SubscriptionCharge: subscription_charges.csv

closed_columns: [Subscription]   # the ETL loads only the attributes listed for these classes""")
with open(os.path.join(ONT, "ontology_v2.yaml"), "w") as f:
    f.write(V2)
