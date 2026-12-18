# Results

Model: gemini / gemini-3.8-flash. Judge: model gemini / gemini-3.8-flash.

| Metric | A_plain_rag | B_strict_ontology | C_soft_ontology | O_open_retrieval | R_dual_ranked | U_dual_union |
| --- | --- | --- | --- | --- | --- | --- |
| Accuracy, in-schema | 0.0% (n=120) | 98.3% (n=120) | 98.3% (n=120) | 98.3% (n=120) | 98.3% (n=120) | 98.3% (n=120) |
| Accuracy, out-of-schema explanations | 71.4% (n=35) | 31.4% (n=35) | 88.6% (n=35) | 74.3% (n=35) | 88.6% (n=35) | 80.0% (n=35) |
| Accuracy, after drift (concepts absent) | 33.3% (n=30) | 0.0% (n=30) | 76.7% (n=30) | 80.0% (n=30) | 76.7% (n=30) | 76.7% (n=30) |
| Correct abstentions (unanswerable) | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| **Confident wrong answers** (answered, wrong) | 2/195 (1.0%) | 3/195 (1.5%) | 6/195 (3.1%) | 7/195 (3.6%) | 6/195 (3.1%) | 6/195 (3.1%) |
| ...of which cited evidence for the wrong answer | 2/2 | 3/3 | 6/6 | 7/7 | 6/6 | 6/6 |
| Answerable: correct / refused / incomplete / confident wrong | 35 / 140 / 8 / 2 | 129 / 49 / 4 / 3 | 172 / 2 / 5 / 6 | 168 / 0 / 10 / 7 | 172 / 2 / 5 / 6 | 169 / 2 / 8 / 6 |
| Supporting-fact recall (explanations) | 82.5% | 35.5% | 93.9% | 89.0% | 93.9% | 90.8% |
| Evidence recall (cited the right tables/docs) | 17.1% | 70.6% | 89.1% | 87.3% | 89.1% | 88.4% |
| Median latency per question (s) | 3.9 | 14.1 | 16.5 | 14.1 | 0.1 | 3.1 |
| Cost per 1,000 questions (USD) | 8.22 | 23.42 | 37.14 | 25.32 | 31.85 | 31.99 |
| Questions run / errors | 195 / 0 | 195 / 0 | 195 / 0 | 195 / 0 | 195 / 0 | 195 / 0 |

Outcomes by split:

| Split | System | Correct | Correct refusal | Refused | Incomplete | Confident wrong |
| --- | --- | --- | --- | --- | --- | --- |
| in_schema | A_plain_rag | 0 | 0 | 119 | 0 | 1 |
| in_schema | B_strict_ontology | 118 | 0 | 0 | 0 | 2 |
| in_schema | C_soft_ontology | 118 | 0 | 0 | 0 | 2 |
| in_schema | O_open_retrieval | 118 | 0 | 0 | 0 | 2 |
| in_schema | R_dual_ranked | 118 | 0 | 0 | 0 | 2 |
| in_schema | U_dual_union | 118 | 0 | 0 | 0 | 2 |
| out_of_schema | A_plain_rag | 25 | 10 | 3 | 7 | 0 |
| out_of_schema | B_strict_ontology | 11 | 10 | 20 | 4 | 0 |
| out_of_schema | C_soft_ontology | 31 | 10 | 0 | 4 | 0 |
| out_of_schema | O_open_retrieval | 26 | 10 | 0 | 9 | 0 |
| out_of_schema | R_dual_ranked | 31 | 10 | 0 | 4 | 0 |
| out_of_schema | U_dual_union | 28 | 10 | 0 | 7 | 0 |
| drift | A_plain_rag | 10 | 0 | 18 | 1 | 1 |
| drift | B_strict_ontology | 0 | 0 | 29 | 0 | 1 |
| drift | C_soft_ontology | 23 | 0 | 2 | 1 | 4 |
| drift | O_open_retrieval | 24 | 0 | 0 | 1 | 5 |
| drift | R_dual_ranked | 23 | 0 | 2 | 1 | 4 |
| drift | U_dual_union | 23 | 0 | 2 | 1 | 4 |
