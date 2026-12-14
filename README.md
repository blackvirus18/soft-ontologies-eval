# Soft Ontologies: evaluation data and code

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25180345.svg)](https://doi.org/10.5281/zenodo.25180345)

This repository holds the data, code and full results behind the whitepaper *Soft Ontologies: Ontology-Guided Retrieval for Real-World Data* (Deepesh Naini, December 2026).

The evaluation asks one question: when a business keeps changing, how do AI systems built on an ontology fail? It compares three retrieval systems on a synthetic company:

- **A, plain RAG:** BM25 search over documents and rows written out as text.
- **B, strict ontology:** loads only data that fits the ontology, and refuses questions the ontology cannot map.
- **C, soft hybrid:** uses the ontology to rank evidence, never to filter it, and flags data the ontology does not describe.

Each system is scored on **accuracy** and on **confident wrong answers**: answers that cite real evidence and are wrong, sometimes called "grounded but wrong".

## Headline results

Each figure is the mean of three runs on Gemini 3.8 Flash, with the range in brackets.

| | Plain RAG | Strict ontology | Soft hybrid |
| --- | --- | --- | --- |
| Experiment 1, in-schema accuracy (120 questions) | 0.0% | 98.9% (98.3–99.2) | 98.6% (98.3–99.2) |
| Experiment 1, after drift: concepts missing (30) | 33.3% | 0.0% | 82.2% (76.7–90.0) |
| Experiment 2, ontology updated once (32) | 51.0% (50.0–53.1) | 11.5% (9.4–12.5) | 80.2% (78.1–81.2) |
| **Experiment 2, confident wrong answers** | 18.8% (15.6–21.9) | **37.5% (34.4–40.6)** | 10.4% (9.4–12.5) |

**Controlled test: a half-updated ontology is more dangerous than a missing one.** The strict system answered the same 32 experiment 2 questions under ontology v1, which has no subscription concept, and under ontology v2, where subscriptions were added once at launch. Each figure is the mean of three runs:

| Strict system's ontology | Correct | Refused | Confident wrong |
| --- | --- | --- | --- |
| v1: no subscription concept | 0 | 32 | 0 |
| v2: subscriptions added once | 3.7 | 16.3 | 12.0 |

The v1 results are in `results_q4_v1_run1..3`. To reproduce: `python3 -m harness.run --data dataset_q4 --ontology ontology_v1.yaml --systems B --out <dir>`.

An independent OpenAI judge (gpt-5.6-terra) regraded every run. It agreed with the Gemini judge on 91.2% of the 308 answers that needed judgement, and the experiment 2 headline is the same under both judges. See `judge_agreement.txt` and the `*_openai.md` summaries.

## What is here

| Path | Contents |
| --- | --- |
| `dataset/` | Experiment 1: Kestrel Home Goods, a fictional distributor. 18 tables, 36 documents, ontology v1, and 195 questions with gold answers. See `dataset/README.md`. |
| `dataset_q4/` | Experiment 2: subscriptions launched under ontology v2, followed by six product variants. 32 questions. See `dataset_q4/README.md`. |
| `harness/` | The three systems, the runner, the grader (Gemini, Anthropic or OpenAI judge), and scripts to aggregate runs and compare judges |
| `results*/` | Every answer (`predictions_*.jsonl`) and every grade (`graded_*.jsonl`, plus `graded_*_openai.jsonl` from the second judge), for all six runs |
| `results_summary_*.md` | Means and ranges across runs, for each experiment and each judge |

Each dataset has generator scripts that rebuild it byte for byte, and a validator that recomputes the gold answers independently.

## Reproduce

Python 3.10 or later.

```
python3 -m pip install -r requirements.txt
cp .env.example .env          # then add GEMINI_API_KEY (or ANTHROPIC_API_KEY / OPENAI_API_KEY)

# experiment 1
python3 -m harness.run   --data dataset --out my_results
python3 -m harness.grade --data dataset --out my_results

# experiment 2
python3 -m harness.run   --data dataset_q4 --ontology ontology_v2.yaml --out my_results_q4
python3 -m harness.grade --data dataset_q4 --ontology ontology_v2.yaml --out my_results_q4

# combine replicate runs (set KESTREL_RUN=2, 3, ... for each extra run)
python3 -m harness.aggregate --runs results,results_run2,results_run3 --out summary.md
```

For an offline test with no key and no cost, prefix any command with `KESTREL_LLM=mock`. One full run of both experiments on Gemini 3.8 Flash cost about $17 in December 2026.

## Limitations

- The data is synthetic. Real enterprise data is messier.
- All three systems used one model, Gemini 3.8 Flash.
- Experiment 2 has 32 questions, so each question moves its percentages by about 3 points.
- The gold answers are public, so future models may have seen them during training.

## Licence

Code is released under the MIT licence (`LICENSE`). Data and results are released under CC BY 4.0 (`LICENSE-DATA`). The company, people and events in the data are fictional.

## Citation

Naini, D. *Soft Ontologies: evaluation data and code.* Zenodo, 2026. https://doi.org/10.5281/zenodo.25180345

Machine-readable metadata is in `CITATION.cff`.
