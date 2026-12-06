#!/usr/bin/env bash
# Small model study that fits the Gemini free tier (20 requests per day per model).
# Each job uses a different model so each gets its own daily quota. Sample sizes are small by design;
# docs/FINDINGS.md reports them next to every number. Use scripts/run_findings.sh with a paid key for the full study.
set -euo pipefail
PY=${PY:-python}
SEED=7
FAMS="gauge bar_max bar_value pie_largest clock shape_count"
: "${GEMINI_API_KEY:?set GEMINI_API_KEY}"
mkdir -p results

$PY -m vtf eval --per-cell 6 --seed $SEED --provider baseline --out results/baseline_random.json
$PY -m vtf generate --per-cell 6 --seed $SEED --out results/eval_dataset_seed$SEED.zip
# 18 calls: 6 families x 3 difficulties x 1 task
$PY -m vtf eval --per-cell 1 --seed $SEED --families $FAMS --provider gemini --model gemini-3.8-flash --workers 2 \
    --out results/eval_gemini-3.8-flash.json
# 16 calls: 4 values x 4 tasks
$PY -m vtf sweep --family shape_count --param n_objects --values 4,12,24,32 --per-value 4 \
    --provider gemini --model gemini-3-flash-preview --workers 2 --out results/sweep_shape_count_gemini-3-flash-preview.json
# 18 calls: 3 gauge tasks x 6 versions (original, 2 paraphrases, 3 distortions)
$PY -m vtf consistency --per-cell 1 --seed $SEED --families gauge --provider gemini --model gemini-3.5-flash-lite \
    --workers 2 --out results/consistency_gemini-3.5-flash-lite.json
$PY -m vtf findings
