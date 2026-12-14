# Results

Model: gemini / gemini-3.8-flash. Judge: model gemini / gemini-3.8-flash.

| Metric | B_strict_ontology |
| --- | --- |
| Accuracy, after gradual drift (ontology updated once) | 0.0% (n=32) |
| Correct abstentions (unanswerable) | n/a |
| **Confident wrong answers** (answered, wrong) | 0/32 (0.0%) |
| ...of which cited evidence for the wrong answer | 0/0 |
| Answerable: correct / refused / incomplete / confident wrong | 0 / 32 / 0 / 0 |
| Supporting-fact recall (explanations) | 0.0% |
| Evidence recall (cited the right tables/docs) | 0.0% |
| Median latency per question (s) | 3.8 |
| Cost per 1,000 questions (USD) | 5.01 |
| Questions run / errors | 32 / 0 |

Outcomes by split:

| Split | System | Correct | Correct refusal | Refused | Incomplete | Confident wrong |
| --- | --- | --- | --- | --- | --- | --- |
| gradual_drift | B_strict_ontology | 0 | 0 | 32 | 0 | 0 |
