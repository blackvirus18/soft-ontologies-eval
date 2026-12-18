# Results

Model: gemini / gemini-3.8-flash. Judge: model gemini / gemini-3.8-flash.

| Metric | A_plain_rag | B_strict_ontology | C_soft_ontology | O_open_retrieval | R_dual_ranked | U_dual_union |
| --- | --- | --- | --- | --- | --- | --- |
| Accuracy, after gradual drift (ontology updated once) | 53.1% (n=32) | 9.4% (n=32) | 81.2% (n=32) | 80.6% (n=31) | 81.2% (n=32) | 81.2% (n=32) |
| Correct abstentions (unanswerable) | n/a | n/a | n/a | n/a | n/a | n/a |
| **Confident wrong answers** (answered, wrong) | 5/32 (15.6%) | 12/32 (37.5%) | 4/32 (12.5%) | 2/31 (6.5%) | 4/32 (12.5%) | 4/32 (12.5%) |
| ...of which cited evidence for the wrong answer | 5/5 | 12/12 | 4/4 | 2/2 | 4/4 | 4/4 |
| Answerable: correct / refused / incomplete / confident wrong | 17 / 9 / 1 / 5 | 3 / 17 / 0 / 12 | 26 / 0 / 2 / 4 | 25 / 2 / 2 / 2 | 26 / 0 / 2 / 4 | 26 / 0 / 2 / 4 |
| Supporting-fact recall (explanations) | 87.5% | 0.0% | 75.0% | 75.0% | 75.0% | 75.0% |
| Evidence recall (cited the right tables/docs) | 52.2% | 21.1% | 67.8% | 69.0% | 67.8% | 67.8% |
| Median latency per question (s) | 11.5 | 14.2 | 18.2 | 14.7 | 0.0 | 0.0 |
| Cost per 1,000 questions (USD) | 27.58 | 30.56 | 71.34 | 33.02 | 62.01 | 62.01 |
| Questions run / errors | 32 / 0 | 32 / 0 | 32 / 0 | 31 / 0 | 32 / 0 | 32 / 0 |

Outcomes by split:

| Split | System | Correct | Correct refusal | Refused | Incomplete | Confident wrong |
| --- | --- | --- | --- | --- | --- | --- |
| gradual_drift | A_plain_rag | 17 | 0 | 9 | 1 | 5 |
| gradual_drift | B_strict_ontology | 3 | 0 | 17 | 0 | 12 |
| gradual_drift | C_soft_ontology | 26 | 0 | 0 | 2 | 4 |
| gradual_drift | O_open_retrieval | 25 | 0 | 2 | 2 | 2 |
| gradual_drift | R_dual_ranked | 26 | 0 | 0 | 2 | 4 |
| gradual_drift | U_dual_union | 26 | 0 | 0 | 2 | 4 |
