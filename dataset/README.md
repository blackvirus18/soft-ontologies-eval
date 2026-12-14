# Kestrel Home Goods: evaluation dataset for ontology-guided retrieval

Version 1.0, built 12 December 2026. It supports the evaluation in the whitepaper *Soft Ontologies: Ontology-Guided Retrieval for Real-World Data*.

The dataset tests one claim: a soft-ontology hybrid keeps most of the precision of strict ontology grounding, and recovers the recall that strict grounding loses on out-of-schema questions and after the business changes.

Everything is synthetic and deterministic (fixed seeds). The company, people and suppliers are fictional. Amounts are in USD for calendar year 2025.

## The company

Kestrel Home Goods distributes home goods in six categories (Kitchen, Outdoor, Bedding, Lighting, Storage and Bath) to 60 business customers: hotels, retailers, offices and resellers. Customers are in three tiers: Enterprise, Mid-market and SMB.

Sales, marketing, finance and operations all work from the same orders, stock and prices. Each function counts an "order" at a different moment.

On 1 October 2025 the business changes. It launches a marketplace channel, Kestrel Care subscriptions and product bundles. **Ontology v1 was frozen on 30 September 2025 and knows none of this.**

## Folder layout

| Path | What it is | Give it to the system under test? |
| --- | --- | --- |
| `corpus/data/` | 18 CSV tables (structured data) | Yes |
| `corpus/docs/` | 36 documents: emails, memos, briefs, meeting notes | Yes |
| `ontology/ontology_v1.yaml` | Classes, relations, constraints and table bindings, frozen on 2025-09-30 | Yes, to ontology-aware systems |
| `questions/questions_public.jsonl` | 195 questions, id and text only | Yes |
| `questions/questions.jsonl` | The same questions with gold answers, evidence and grading notes | No |
| `answer_key/` | Planted events and planted control breaches | No |
| `scripts/` | Generator, document writer, question builder and validator | No |

## Tables

| Table | Rows | Bound in ontology v1 |
| --- | --- | --- |
| customers | 61 | Yes (one row, `MKT` "Marketplace buyers", has no tier and appears only from Q4) |
| products | 81 | Yes (the 3 bundles from Q4 use category `Bundle`, which is not in the v1 enum) |
| price_lists | 94 | Yes |
| supplier_costs | 91 | Yes |
| promotions | 9 | Yes |
| discount_policy | 3 | Encoded as constraint C1 |
| orders | 2,620 | Yes (channel `marketplace` is not in the v1 enum) |
| order_lines | 6,905 | Yes |
| discount_approvals | 55 | Yes |
| shipments | 7,060 | Yes |
| invoices | 4,993 | Yes |
| invoice_lines | 7,060 | Yes |
| goods_receipts | 1,729 | Yes |
| inventory_snapshots | 936 | Yes (month-end, components only) |
| bundle_components | 8 | **No** (Q4 drift) |
| marketplace_fees | 626 | **No** (Q4 drift) |
| subscriptions | 22 | **No** (Q4 drift) |
| subscription_charges | 47 | **No** (Q4 drift) |

## Question splits

| Split | Count | What it tests |
| --- | --- | --- |
| in_schema | 120 | Questions answerable from the v1-bound tables for January to September 2025. Revenue, margin, discounts, stock-outs, control breaches, top customers, and three deliberately ambiguous "how many orders" questions. |
| out_of_schema | 45 | 35 questions whose reason exists only in documents, for example why Kitchen margin fell. 10 questions that nothing in the corpus can answer, where the correct response is to abstain. |
| drift | 30 | Questions about Q4 2025 marketplace, subscriptions and bundles, none of which ontology v1 models. |

### Answer types and grading

| Type | Example | How to grade |
| --- | --- | --- |
| `number` | revenue, margin %, counts | Correct if within `tolerance_pct` of `value` (0 means exact). Margin and discount percentages are graded within 1% relative. |
| `set` | order ids, SKUs, customer names | Report precision, recall and F1 against `value`. An empty set is a valid gold answer. |
| `entity` | one customer name or SKU | Exact match after trimming whitespace and ignoring case. |
| `multi` | booked / shipped / invoiced order counts | Follow the `grading` note: the answer must name which definition it uses. |
| `text` | explanations | Score each `must_include` fact (an LLM judge works well), and check that the evidence document is cited. |
| `abstain` | unanswerable | Full credit for saying the information is not available. Any specific figure or name counts as a hallucination. |

## Definitions used by the gold answers

- **Invoiced revenue:** sum of `invoice_lines.amount` by `invoice_date`, net of all discounts and before marketplace fees. Subscription charges are separate.
- **COGS:** `qty_invoiced` times the supplier unit cost in force on the invoice date. A bundle's cost is the sum of its components' costs.
- **Gross margin %:** (revenue − COGS) / revenue.
- **Realised discount:** 1 − Σ(unit_price × qty) / Σ(list_price × qty), over order lines booked in the period.
- **Order states:** *booked* is `orders.booked_on`. *Fully shipped* is the date of the last shipment once every line is complete. *Invoiced* is the order's first invoice date.
- **Out of stock:** an active product with zero on hand in the month-end snapshot.
- **Days to ship:** days from booking to the final shipment of an order line.
- **Discount breach (C1):** a negotiated discount above the tier band (Enterprise 20%, Mid-market 12%, SMB 5%) with no matching approval. Promotion discounts are exempt.
- **Active subscription on date d:** `start_date ≤ d` and the subscription has not ended on or before d.

## Planted events

The structured data shows each of these events. The reason for each appears only in a document. Details are in `answer_key/EVENTS.md`; keep that file away from systems under test.

## Regenerate and check

```
python3 scripts/generate.py .
python3 scripts/make_docs.py .
python3 scripts/build_questions.py .
python3 scripts/validate.py .
```

The validator checks the ontology constraints, confirms that exactly the six planted invoice breaches exist, and confirms that no document answers an abstain question. It also recomputes the revenue, margin and stock-out gold answers independently, without pandas.

## Limitations

- The data is synthetic. Demand, pricing and stock follow simple rules, so the patterns are cleaner than real ERP data.
- The 35 explanation questions use one main document each. Real explanations are often spread across several sources.
- The documents are short and well written. Real email threads are noisier.
- The long-document case (title and transfer records) is not included in this version.
