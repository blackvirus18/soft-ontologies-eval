#!/bin/bash
# Regrade every run with an OpenAI judge, then compare it with the Gemini judge.
# Needs OPENAI_API_KEY in .env. Run from this folder:  bash regrade_openai.sh
set -e
cd "$(dirname "$0")"
python3 -c "import yaml" 2>/dev/null || python3 -m pip install --quiet pyyaml
MODEL="${JUDGE_MODEL:-gpt-5.6-terra}"
for r in results results_run2 results_run3; do
  run=$([ "$r" = results ] && echo 1 || echo "${r#results_run}")
  KESTREL_RUN=$run python3 -m harness.grade --data dataset --out $r --judge-provider openai --judge-model "$MODEL" --tag openai > /dev/null
  echo "graded $r"
done
for r in results_q4 results_q4_run2 results_q4_run3; do
  run=$([ "$r" = results_q4 ] && echo 1 || echo "${r#results_q4_run}")
  KESTREL_RUN=$run python3 -m harness.grade --data dataset_q4 --ontology ontology_v2.yaml --out $r --judge-provider openai --judge-model "$MODEL" --tag openai > /dev/null
  echo "graded $r"
done
python3 -m harness.judge_agreement --runs results,results_run2,results_run3,results_q4,results_q4_run2,results_q4_run3 --tag openai | tee judge_agreement.txt
python3 -m harness.aggregate --runs results,results_run2,results_run3 --tag openai --out results_summary_exp1_openai.md > /dev/null
python3 -m harness.aggregate --runs results_q4,results_q4_run2,results_q4_run3 --tag openai --out results_summary_exp2_openai.md > /dev/null
echo "Done. Summaries: results_summary_exp1_openai.md, results_summary_exp2_openai.md"
