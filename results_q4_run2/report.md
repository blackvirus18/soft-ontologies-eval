# Results

Model: gemini / gemini-3.8-flash. Judge: model gemini / gemini-3.8-flash.

| Metric | A_plain_rag | B_strict_ontology | C_soft_ontology | O_open_retrieval | R_dual_ranked | U_dual_union |
| --- | --- | --- | --- | --- | --- | --- |
| Accuracy, after gradual drift (ontology updated once) | 50.0% (n=32) | 12.5% (n=32) | 78.1% (n=32) | 81.2% (n=32) | 78.1% (n=32) | 78.1% (n=32) |
| Correct abstentions (unanswerable) | n/a | n/a | n/a | n/a | n/a | n/a |
| **Confident wrong answers** (answered, wrong) | 6/32 (18.8%) | 13/32 (40.6%) | 3/32 (9.4%) | 3/32 (9.4%) | 3/32 (9.4%) | 3/32 (9.4%) |
| ...of which cited evidence for the wrong answer | 6/6 | 13/13 | 3/3 | 3/3 | 3/3 | 3/3 |
| Answerable: correct / refused / incomplete / confident wrong | 16 / 8 / 2 / 6 | 4 / 15 / 0 / 13 | 25 / 2 / 2 / 3 | 26 / 1 / 2 / 3 | 25 / 2 / 2 / 3 | 25 / 2 / 2 / 3 |
| Supporting-fact recall (explanations) | 75.0% | 0.0% | 75.0% | 75.0% | 75.0% | 75.0% |
| Evidence recall (cited the right tables/docs) | 51.8% | 24.2% | 65.2% | 71.0% | 65.2% | 65.2% |
| Median latency per question (s) | 13.6 | 20.0 | 15.7 | 17.0 | 0.0 | 0.0 |
| Cost per 1,000 questions (USD) | 28.39 | 31.52 | 68.60 | 41.60 | 59.55 | 59.55 |
| Questions run / errors | 32 / 0 | 32 / 0 | 32 / 0 | 32 / 0 | 32 / 0 | 32 / 0 |

Outcomes by split:

| Split | System | Correct | Correct refusal | Refused | Incomplete | Confident wrong |
| --- | --- | --- | --- | --- | --- | --- |
| gradual_drift | A_plain_rag | 16 | 0 | 8 | 2 | 6 |
| gradual_drift | B_strict_ontology | 4 | 0 | 15 | 0 | 13 |
| gradual_drift | C_soft_ontology | 25 | 0 | 2 | 2 | 3 |
| gradual_drift | O_open_retrieval | 26 | 0 | 1 | 2 | 3 |
| gradual_drift | R_dual_ranked | 25 | 0 | 2 | 2 | 3 |
| gradual_drift | U_dual_union | 25 | 0 | 2 | 2 | 3 |
