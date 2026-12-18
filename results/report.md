# Results

Model: gemini / gemini-3.8-flash. Judge: model gemini / gemini-3.8-flash.

| Metric | A_plain_rag | B_strict_ontology | C_soft_ontology | O_open_retrieval | R_dual_ranked | U_dual_union |
| --- | --- | --- | --- | --- | --- | --- |
| Accuracy, in-schema | 0.0% (n=120) | 99.2% (n=120) | 99.2% (n=120) | 98.3% (n=120) | 99.2% (n=120) | 99.2% (n=120) |
| Accuracy, out-of-schema explanations | 74.3% (n=35) | 37.1% (n=35) | 88.6% (n=35) | 80.0% (n=35) | 91.4% (n=35) | 80.0% (n=35) |
| Accuracy, after drift (concepts absent) | 33.3% (n=30) | 0.0% (n=30) | 90.0% (n=30) | 83.3% (n=30) | 86.7% (n=30) | 86.7% (n=30) |
| Correct abstentions (unanswerable) | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| **Confident wrong answers** (answered, wrong) | 2/195 (1.0%) | 2/195 (1.0%) | 3/195 (1.5%) | 6/195 (3.1%) | 4/195 (2.1%) | 4/195 (2.1%) |
| ...of which cited evidence for the wrong answer | 2/2 | 2/2 | 3/3 | 6/6 | 4/4 | 4/4 |
| Answerable: correct / refused / incomplete / confident wrong | 36 / 140 / 7 / 2 | 132 / 48 / 3 / 2 | 177 / 0 / 5 / 3 | 171 / 0 / 8 / 6 | 177 / 0 / 4 / 4 | 173 / 0 / 8 / 4 |
| Supporting-fact recall (explanations) | 83.3% | 39.0% | 93.9% | 90.8% | 94.7% | 90.8% |
| Evidence recall (cited the right tables/docs) | 18.0% | 70.8% | 89.1% | 87.9% | 88.7% | 88.2% |
| Median latency per question (s) | 4.0 | 13.7 | 16.6 | 14.5 | 2.8 | 14.2 |
| Cost per 1,000 questions (USD) | 8.27 | 23.19 | 35.91 | 24.27 | 32.79 | 32.62 |
| Questions run / errors | 195 / 0 | 195 / 0 | 195 / 0 | 195 / 0 | 195 / 0 | 195 / 0 |

Outcomes by split:

| Split | System | Correct | Correct refusal | Refused | Incomplete | Confident wrong |
| --- | --- | --- | --- | --- | --- | --- |
| in_schema | A_plain_rag | 0 | 0 | 119 | 0 | 1 |
| in_schema | B_strict_ontology | 119 | 0 | 0 | 0 | 1 |
| in_schema | C_soft_ontology | 119 | 0 | 0 | 0 | 1 |
| in_schema | O_open_retrieval | 118 | 0 | 0 | 0 | 2 |
| in_schema | R_dual_ranked | 119 | 0 | 0 | 0 | 1 |
| in_schema | U_dual_union | 119 | 0 | 0 | 0 | 1 |
| out_of_schema | A_plain_rag | 26 | 10 | 3 | 6 | 0 |
| out_of_schema | B_strict_ontology | 13 | 10 | 19 | 3 | 0 |
| out_of_schema | C_soft_ontology | 31 | 10 | 0 | 4 | 0 |
| out_of_schema | O_open_retrieval | 28 | 10 | 0 | 7 | 0 |
| out_of_schema | R_dual_ranked | 32 | 10 | 0 | 3 | 0 |
| out_of_schema | U_dual_union | 28 | 10 | 0 | 7 | 0 |
| drift | A_plain_rag | 10 | 0 | 18 | 1 | 1 |
| drift | B_strict_ontology | 0 | 0 | 29 | 0 | 1 |
| drift | C_soft_ontology | 27 | 0 | 0 | 1 | 2 |
| drift | O_open_retrieval | 25 | 0 | 0 | 1 | 4 |
| drift | R_dual_ranked | 26 | 0 | 0 | 1 | 3 |
| drift | U_dual_union | 26 | 0 | 0 | 1 | 3 |
