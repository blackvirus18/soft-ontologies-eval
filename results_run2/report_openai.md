# Results

Model: gemini / gemini-3.8-flash. Judge: model openai / gpt-5.6-terra.

| Metric | A_plain_rag | B_strict_ontology | C_soft_ontology |
| --- | --- | --- | --- |
| Accuracy, in-schema | 0.0% (n=120) | 99.2% (n=120) | 100.0% (n=120) |
| Accuracy, out-of-schema explanations | 74.3% (n=35) | 34.3% (n=35) | 91.4% (n=35) |
| Accuracy, after drift (concepts absent) | 33.3% (n=30) | 0.0% (n=30) | 80.0% (n=30) |
| Correct abstentions (unanswerable) | 10/10 | 10/10 | 10/10 |
| **Confident wrong answers** (answered, wrong) | 1/195 (0.5%) | 2/195 (1.0%) | 3/195 (1.5%) |
| ...of which cited evidence for the wrong answer | 1/1 | 2/2 | 3/3 |
| Answerable: correct / refused / incomplete / confident wrong | 36 / 140 / 8 / 1 | 131 / 48 / 4 / 2 | 176 / 1 / 5 / 3 |
| Supporting-fact recall (explanations) | 84.2% | 38.2% | 95.6% |
| Evidence recall (cited the right tables/docs) | 18.9% | 71.2% | 88.9% |
| Median latency per question (s) | 4.0 | 14.7 | 16.1 |
| Cost per 1,000 questions (USD) | 8.58 | 22.16 | 35.29 |
| Questions run / errors | 195 / 0 | 195 / 0 | 195 / 0 |

Outcomes by split:

| Split | System | Correct | Correct refusal | Refused | Incomplete | Confident wrong |
| --- | --- | --- | --- | --- | --- | --- |
| in_schema | A_plain_rag | 0 | 0 | 119 | 0 | 1 |
| in_schema | B_strict_ontology | 119 | 0 | 0 | 0 | 1 |
| in_schema | C_soft_ontology | 120 | 0 | 0 | 0 | 0 |
| out_of_schema | A_plain_rag | 26 | 10 | 3 | 6 | 0 |
| out_of_schema | B_strict_ontology | 12 | 10 | 19 | 4 | 0 |
| out_of_schema | C_soft_ontology | 32 | 10 | 0 | 3 | 0 |
| drift | A_plain_rag | 10 | 0 | 18 | 2 | 0 |
| drift | B_strict_ontology | 0 | 0 | 29 | 0 | 1 |
| drift | C_soft_ontology | 24 | 0 | 1 | 2 | 3 |
