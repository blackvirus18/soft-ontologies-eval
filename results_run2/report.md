# Results

Model: gemini / gemini-3.8-flash. Judge: model gemini / gemini-3.8-flash.

| Metric | A_plain_rag | B_strict_ontology | C_soft_ontology | O_open_retrieval | R_dual_ranked | U_dual_union |
| --- | --- | --- | --- | --- | --- | --- |
| Accuracy, in-schema | 0.0% (n=120) | 99.2% (n=120) | 98.3% (n=120) | 95.8% (n=120) | 98.3% (n=120) | 98.3% (n=120) |
| Accuracy, out-of-schema explanations | 74.3% (n=35) | 34.3% (n=35) | 91.4% (n=35) | 74.3% (n=35) | 91.4% (n=35) | 82.9% (n=35) |
| Accuracy, after drift (concepts absent) | 33.3% (n=30) | 0.0% (n=30) | 80.0% (n=30) | 86.7% (n=30) | 80.0% (n=30) | 80.0% (n=30) |
| Correct abstentions (unanswerable) | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| **Confident wrong answers** (answered, wrong) | 2/195 (1.0%) | 2/195 (1.0%) | 6/195 (3.1%) | 8/195 (4.1%) | 6/195 (3.1%) | 6/195 (3.1%) |
| ...of which cited evidence for the wrong answer | 2/2 | 2/2 | 6/6 | 8/8 | 6/6 | 6/6 |
| Answerable: correct / refused / incomplete / confident wrong | 36 / 140 / 7 / 2 | 131 / 48 / 4 / 2 | 174 / 1 / 4 / 6 | 167 / 0 / 10 / 8 | 174 / 1 / 4 / 6 | 171 / 1 / 7 / 6 |
| Supporting-fact recall (explanations) | 83.3% | 38.2% | 94.7% | 89.0% | 94.7% | 91.7% |
| Evidence recall (cited the right tables/docs) | 18.9% | 71.2% | 88.9% | 88.3% | 88.9% | 87.9% |
| Median latency per question (s) | 4.0 | 14.7 | 16.1 | 14.1 | 0.1 | 0.3 |
| Cost per 1,000 questions (USD) | 8.58 | 22.16 | 35.29 | 24.24 | 29.93 | 30.03 |
| Questions run / errors | 195 / 0 | 195 / 0 | 195 / 0 | 195 / 0 | 195 / 0 | 195 / 0 |

Outcomes by split:

| Split | System | Correct | Correct refusal | Refused | Incomplete | Confident wrong |
| --- | --- | --- | --- | --- | --- | --- |
| in_schema | A_plain_rag | 0 | 0 | 119 | 0 | 1 |
| in_schema | B_strict_ontology | 119 | 0 | 0 | 0 | 1 |
| in_schema | C_soft_ontology | 118 | 0 | 0 | 0 | 2 |
| in_schema | O_open_retrieval | 115 | 0 | 0 | 0 | 5 |
| in_schema | R_dual_ranked | 118 | 0 | 0 | 0 | 2 |
| in_schema | U_dual_union | 118 | 0 | 0 | 0 | 2 |
| out_of_schema | A_plain_rag | 26 | 10 | 3 | 6 | 0 |
| out_of_schema | B_strict_ontology | 12 | 10 | 19 | 4 | 0 |
| out_of_schema | C_soft_ontology | 32 | 10 | 0 | 3 | 0 |
| out_of_schema | O_open_retrieval | 26 | 10 | 0 | 9 | 0 |
| out_of_schema | R_dual_ranked | 32 | 10 | 0 | 3 | 0 |
| out_of_schema | U_dual_union | 29 | 10 | 0 | 6 | 0 |
| drift | A_plain_rag | 10 | 0 | 18 | 1 | 1 |
| drift | B_strict_ontology | 0 | 0 | 29 | 0 | 1 |
| drift | C_soft_ontology | 24 | 0 | 1 | 1 | 4 |
| drift | O_open_retrieval | 26 | 0 | 0 | 1 | 3 |
| drift | R_dual_ranked | 24 | 0 | 1 | 1 | 4 |
| drift | U_dual_union | 24 | 0 | 1 | 1 | 4 |
