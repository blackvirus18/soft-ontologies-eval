# Planted events (answer key: do not index)

| Event | Where it shows in the data | Explaining document |
| --- | --- | --- |
| Kitchen supplier cost rises 18% from 1 July | Kitchen gross margin about 43% in Q2, about 34% in Q3 | DOC-001 (supplier email) |
| Summer Clearance: 25% off Outdoor, 15 July to 31 August | Outdoor gross margin about 42% in Q2, about 29% in Q3; Outdoor volume up | DOC-002 (campaign brief) |
| Outdoor and Storage containers held at port, 20 August to 30 September | No receipts for those categories; Outdoor lines booked in September take about 26 days to ship; 19 active SKUs out of stock at end of September | DOC-003 (operations incident note) |
| Harbor Hotels Group gets 22% on Bedding in Q2, approved by the CFO | 22% negotiated discounts above the 20% band, each with a CFO approval record | DOC-004 (meeting notes) |
| Lighting list prices rise 12% from 1 April | Price list PL-2025-B; Lighting margin rises from about 43% to about 49% | DOC-005 (pricing memo) |
| Six products discontinued during 2025, then cleared at 30% off | `products.discontinued_on`; clearance promotions PRM-04 to PRM-09 | DOC-006 (discontinuation memo), DOC-005 |
| Northgate Offices (C011) stops ordering after May | Last order 22 May 2025 | DOC-007 (account note) |
| Spring Refresh: 10% off Bath in March | Bath March revenue about 2.2× the January and February average | DOC-008 (campaign recap) |
| Billing sync bug over-invoices six lines | 6 invoice lines bill more units than were shipped (listed in `planted.csv`) | DOC-010 (financial controller email) |
| Q4 launches: marketplace (12% fee), Kestrel Care subscriptions, bundles | Unbound tables; direct channel share falls from about 64% to about 58% | DOC-009 (commercial memo) |

Constraint violations a strict system should catch:
- C1 discount breaches without approval: 27 order lines, January to September.
- C3 invoiced quantity above shipped quantity: the 6 planted lines.
- C5 orders without a tiered customer: every marketplace order from Q4 onward. This is drift, not an error.
