# Results

Model: gemini / gemini-3.8-flash. Judge: model openai / gpt-5.6-terra.

| Metric | A_plain_rag | B_strict_ontology | C_soft_ontology |
| --- | --- | --- | --- |
| Accuracy, after gradual drift (ontology updated once) | 50.0% (n=32) | 12.5% (n=32) | 84.4% (n=32) |
| Correct abstentions (unanswerable) | n/a | n/a | n/a |
| **Confident wrong answers** (answered, wrong) | 7/32 (21.9%) | 11/32 (34.4%) | 3/32 (9.4%) |
| ...of which cited evidence for the wrong answer | 7/7 | 11/11 | 3/3 |
| Answerable: correct / refused / incomplete / confident wrong | 16 / 7 / 2 / 7 | 4 / 17 / 0 / 11 | 27 / 1 / 1 / 3 |
| Supporting-fact recall (explanations) | 75.0% | 0.0% | 87.5% |
| Evidence recall (cited the right tables/docs) | 53.3% | 24.2% | 67.3% |
| Median latency per question (s) | 13.9 | 14.8 | 17.9 |
| Cost per 1,000 questions (USD) | 29.26 | 24.83 | 63.74 |
| Questions run / errors | 32 / 0 | 32 / 0 | 32 / 0 |

Outcomes by split:

| Split | System | Correct | Correct refusal | Refused | Incomplete | Confident wrong |
| --- | --- | --- | --- | --- | --- | --- |
| gradual_drift | A_plain_rag | 16 | 0 | 7 | 2 | 7 |
| gradual_drift | B_strict_ontology | 4 | 0 | 17 | 0 | 11 |
| gradual_drift | C_soft_ontology | 27 | 0 | 1 | 1 | 3 |
