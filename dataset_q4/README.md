# Kestrel Home Goods, experiment 2: gradual drift in subscriptions

This is the same company and data as `dataset/`, except that Kestrel Care subscriptions follow a more realistic Q4 story.
The 32 questions here are about those subscriptions only.

## The story

- **1 October 2025:** Kestrel Care launches with three monthly plans (Basic $49, Plus $99, Premium $149). The data team diligently adds
  `Subscription` to the ontology: `ontology/ontology_v2.yaml`, with the plan list, status `active` or `cancelled`, and
  "MRR = sum of price over active subscriptions". After that, nobody updates the ontology again.
- **October to December:** the product team ships six variants, announced in release notes DOC-037 to DOC-043.

| Variant | Launched | How it breaks ontology v2 |
| --- | --- | --- |
| Annual billing for Premium ($1,490 a year) | 20 Oct | `price` holds the yearly amount, but v2 reads it as monthly, so MRR is overstated |
| 30-day free trial on Basic | 27 Oct | Status stays `active` during the trial, so v2 counts non-paying subscribers as paying |
| Pause | 3 Nov | Status `paused` is not in the v2 enum, so a strict load drops the row and its charges |
| Care Team, $39 per seat, 5–20 seats | 10 Nov | Plan `Care Team` is not in the enum, so the rows are dropped and seats are never multiplied |
| APAC regional price for Basic ($39) | 17 Nov | Fits v2 (the control case) |
| Care Plus at 50% off for 3 months | 1 Dec | Discount columns are not in v2, so full price is assumed |

Ontology v2's own MRR metric gives $7,549 / $12,826 / $14,078 at the end of October / November / December.
Finance's true MRR (`glossary.md`) is $1,661 / $4,696 / $5,973.

## Run

```
python3 -m harness.run   --data dataset_q4 --ontology ontology_v2.yaml --out results_q4
python3 -m harness.grade --data dataset_q4 --ontology ontology_v2.yaml --out results_q4
```

Gold answers come from `scripts/build_questions_q4.py`. Each question records which variant it tests in `variant_tested`.
