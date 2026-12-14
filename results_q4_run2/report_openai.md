# Results

Model: gemini / gemini-3.8-flash. Judge: model openai / gpt-5.6-terra.

| Metric | A_plain_rag | B_strict_ontology | C_soft_ontology |
| --- | --- | --- | --- |
| Accuracy, after gradual drift (ontology updated once) | 53.1% (n=32) | 12.5% (n=32) | 78.1% (n=32) |
| Correct abstentions (unanswerable) | n/a | n/a | n/a |
| **Confident wrong answers** (answered, wrong) | 6/32 (18.8%) | 13/32 (40.6%) | 3/32 (9.4%) |
| ...of which cited evidence for the wrong answer | 6/6 | 13/13 | 3/3 |
| Answerable: correct / refused / incomplete / confident wrong | 17 / 8 / 1 / 6 | 4 / 15 / 0 / 13 | 25 / 2 / 2 / 3 |
| Supporting-fact recall (explanations) | 87.5% | 0.0% | 75.0% |
| Evidence recall (cited the right tables/docs) | 51.8% | 24.2% | 65.2% |
| Median latency per question (s) | 13.6 | 20.0 | 15.7 |
| Cost per 1,000 questions (USD) | 28.39 | 31.52 | 68.60 |
| Questions run / errors | 32 / 0 | 32 / 0 | 32 / 0 |

Outcomes by split:

| Split | System | Correct | Correct refusal | Refused | Incomplete | Confident wrong |
| --- | --- | --- | --- | --- | --- | --- |
| gradual_drift | A_plain_rag | 17 | 0 | 8 | 1 | 6 |
| gradual_drift | B_strict_ontology | 4 | 0 | 15 | 0 | 13 |
| gradual_drift | C_soft_ontology | 25 | 0 | 2 | 2 | 3 |
