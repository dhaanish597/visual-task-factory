#!/usr/bin/env bash
# Produce every result file that docs/FINDINGS.md is built from, then rebuild FINDINGS.md.
# Needs GEMINI_API_KEY. Adds a second model if OPENAI_API_KEY or ANTHROPIC_API_KEY is set.
set -euo pipefail
PY=${PY:-python}
SEED=7
mkdir -p results

$PY -m vtf eval --per-cell 6 --seed $SEED --provider baseline --out results/baseline_random.json
$PY -m vtf generate --per-cell 6 --seed $SEED --out results/eval_dataset_seed$SEED.zip

if [ -n "${GEMINI_API_KEY:-}" ]; then
  $PY -m vtf eval --per-cell 6 --seed $SEED --provider gemini --model gemini-3.5-flash --workers 8 --out results/eval_gemini-3.5-flash.json
  $PY -m vtf sweep --family shape_count --param n_objects --values 4,8,12,16,24,32 --per-value 8 --refine 6 \
      --provider gemini --model gemini-3.5-flash --workers 8 --out results/sweep_shape_count_gemini.json
  $PY -m vtf sweep --family bar_max --param gap_pct --values 30,20,12,8,5,3,2,1 --per-value 8 --refine 6 \
      --provider gemini --model gemini-3.5-flash --workers 8 --out results/sweep_bar_max_gemini.json
  $PY -m vtf consistency --per-cell 2 --seed $SEED --provider gemini --model gemini-3.5-flash --workers 8 \
      --out results/consistency_gemini-3.5-flash.json
else
  echo "GEMINI_API_KEY not set: only the baseline was run" >&2
fi
if [ -n "${OPENAI_API_KEY:-}" ]; then
  $PY -m vtf eval --per-cell 6 --seed $SEED --provider openai --model gpt-4o-mini --out results/eval_gpt-4o-mini.json
fi
if [ -n "${ANTHROPIC_API_KEY:-}" ]; then
  $PY -m vtf eval --per-cell 6 --seed $SEED --provider anthropic --model claude-haiku-4-5 --out results/eval_claude-haiku-4-5.json
fi
$PY -m vtf findings
