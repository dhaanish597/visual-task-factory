# VeriVis: Visual Task Factory

Submission for the Innodata AI Hackathon 2026, Challenge 02, Track 2 (Visual Problem and Model Evaluation).

Live demo: https://verivis.streamlit.app

Demo video: https://drive.google.com/file/d/1wnST2TflpVj7Hf_YibyLCBkE9QxTZ5JV/view?usp=sharing

AI assistants are now asked to read dashboards, business reports and photos of meters and instruments. VeriVis tests how well they do it. It generates chart and gauge images with questions about them, checks every answer with an independent pixel-level verifier, and scores vision-language models against those verified answers. It then pushes one difficulty knob at a time to find where each model breaks, and checks whether the model's answer survives a reworded question or a slightly degraded image.

Charts and gauges are the practical image family. Shape scenes are a controlled perception probe: they show whether a failure comes from counting or spatial reasoning rather than from chart reading.

## Quickstart

Local (Python 3.10+):

```bash
pip install -r requirements.txt && streamlit run app.py
```

Docker (the image judges will run):

```bash
docker build -t verivis . && docker run -p 7860:7860 verivis
```

Then open http://localhost:7860. The CLI runs in the same image:

```bash
docker run --rm verivis python -m vtf mutation --per-cell 2 --out /tmp/m.md
```

The live demo runs on Streamlit Community Cloud from `main` with `app.py` as the entry point, and `GEMINI_API_KEY` is set as an app secret. The same Docker image also runs on a Hugging Face Docker Space (`sdk: docker`, `app_port: 7860` in the Space README header), which needs a paid Hugging Face plan.

## Task families

| family | question | what gets harder |
|---|---|---|
| `gauge` | What value does the gauge read? | more minor ticks, non-zero or negative minimum, every other major labelled, needle between ticks |
| `bar_max` | Which category has the tallest bar? | 4 to 10 bars, runner-up within 2 to 5%, gridlines removed |
| `bar_value` | What is the value of bar X? | more bars, no gridlines, tolerance tightens |
| `line_peak` | Which month had the highest value? | 6 to 12 points, runner-up within a few units |
| `pie_largest` | Which category has the largest share? | 3 to 7 slices, top two within 1 to 2 points, legend lookup |
| `clock` | What time does the clock show? | any minute instead of multiples of 5, numerals removed |
| `shape_count` | How many red circles are there? | 5 to 34 objects, smaller shapes, confusable colours, absent targets (answer 0) |
| `spatial` | Is the blue square left of the green circle? | separation drops from 120+ px to 10 to 45 px |

The gauge is an industrial dial for pressure (bar) or temperature (°C) with a 270° sweep. Its scoring tolerance is tied to the minor tick spacing: half a tick at easy and medium, 0.3 of a tick at hard.

Each task has its own SHA-256-derived seed, so the same master seed rebuilds the same dataset byte for byte, and every run checks this. A task ships only if the verifier, which never sees the answer, reads the same answer from the pixels. Numeric reads must agree within half the scoring tolerance. Ambiguous draws are thrown away and redrawn, and the rejection log ships with the dataset. `docs/TECHNICAL.md` has the details.

## CLI reference

```bash
python -m vtf families
python -m vtf generate --per-cell 20 --seed 7 --out dataset.zip
python -m vtf eval --per-cell 6 --provider gemini --model gemini-3.5-flash --out results/eval_gemini-3.5-flash.json
python -m vtf eval --per-cell 6 --provider baseline --out results/baseline_random.json
python -m vtf sweep --family bar_max --param gap_pct --values 30,20,12,8,5,3,2,1 --per-value 8 --refine 6 \
    --provider gemini --out results/sweep_bar_max_gemini.json
python -m vtf consistency --per-cell 2 --provider gemini --out results/consistency_gemini-3.5-flash.json
python -m vtf mutation --per-cell 10 --out validation/mutation_report.md
python -m vtf gate-report --per-cell 40 --out validation/generation_report.json
python -m vtf findings
pytest -q
```

Providers are `gemini`, `openai` (any OpenAI-compatible endpoint via `--base-url`), `anthropic` and `baseline`. Keys come from `GEMINI_API_KEY`, `OPENAI_API_KEY` and `ANTHROPIC_API_KEY`, or in the app from `.streamlit/secrets.toml`, which is gitignored.

`sweep` holds everything fixed except one parameter: `n_objects` (shape_count), `gap_pct` (bar_max), `separation_px` (spatial), `minor_per_major` (gauge) or `numerals` (clock). List values from easiest to hardest. It reports accuracy per value, chance from the random baseline, and the breaking point, which is the first value where accuracy drops below the midpoint between the best accuracy and chance. `--refine K` adds K fresh tasks at midpoints on both sides of the breaking point and at the point itself. A PNG curve is saved next to the JSON.

`consistency` asks each verified task in its original form, in its two other paraphrases, and under three photometric distortions (JPEG quality 35, 60% downscale and back, Gaussian blur radius 0.8). It reports accuracy on originals, accuracy on variants, and the flip rate: the share of tasks where the model's parsed answer changes between versions.

`mutation` breaks verified tasks on purpose and checks that the gate rejects every broken one.

`scripts/run_findings.sh` runs the full model evaluation (eval, two sweeps, one consistency run) and rebuilds `docs/FINDINGS.md` from the result files. `scripts/run_findings_free_tier.sh` is the small version that fits a free-tier key.

## Deliverables

| guide deliverable | where |
|---|---|
| Runnable source code with setup instructions | `vtf/`, `app.py`, `Dockerfile`, this README |
| Sample outputs | `samples/dataset_seed7.zip` (72 tasks), `samples/images/` (2 per family with question and answer), `samples/results/` |
| Validation evidence | `validation/pytest.log`, `validation/generation_report.json`, `validation/mutation_report.md` |
| Technical explanation | `docs/TECHNICAL.md` |
| Walkthrough demo video | https://drive.google.com/file/d/1wnST2TflpVj7Hf_YibyLCBkE9QxTZ5JV/view?usp=sharing |
| Model findings | `docs/FINDINGS.md`, `results/` |

## Validation numbers

These come from `validation/` and `results/`:

- 70 tests pass (`validation/pytest.log`).
- A 40-per-cell build with seed 7 accepted 960 tasks. 38 draws were rejected at generation, 2 by the verifier, and 13 as duplicates. All 960 were byte-identical on rebuild (`validation/generation_report.json`).
- Mutation testing killed 474 of 474 mutants across all 8 families, and the gate accepted all 240 unmodified controls (`validation/mutation_report.md`).
- The random baseline scores 18.8% overall on a 144-task eval (`results/baseline_random.json`).

## Headline findings

These come from `docs/FINDINGS.md`, which is generated from `results/`. The key was on the Gemini free tier (20 requests per day per model), so this is a small study spread over three models. Treat the numbers as signals, not benchmarks.

- `gemini-3.8-flash` answered 16 of 17 tasks correctly (94.1%) across gauge, bar, pie, clock and counting tasks; the random baseline scores 18.8%. Its one miss was a gauge: it read 30 where the needle shows 31.8 (`results/eval_gemini-3.8-flash.json`).
- Gauges were its weakest family: 50.0% (n=2 valid). Every other family scored 100% on its 3 tasks.
- On counting scenes, `gemini-3-flash-preview` stayed at 100% from 4 to 32 objects (4 tasks per size), so its breaking point lies beyond this range (`results/sweep_shape_count_gemini-3-flash-preview.json`).
- On 3 gauge tasks, `gemini-3.5-flash-lite` changed its answer between wordings or distortions on 2 of them (flip rate 66.7%), scoring 33.3% on originals and 73.3% on variants (`results/consistency_gemini-3.5-flash-lite.json`).

`scripts/run_findings_free_tier.sh` reproduces these runs. `scripts/run_findings.sh` runs the full study (about 600 calls) on one model when a paid key is available.

## Layout

```
vtf/core.py         Task record, registry, seeding
vtf/families.py     7 generators and their pixel verifiers
vtf/gauge.py        industrial gauge family
vtf/pipeline.py     verification gate, determinism check, export, evaluation
vtf/scoring.py      answer parsing and tolerance scoring
vtf/models.py       Gemini, OpenAI, Anthropic and baseline adapters
vtf/sweep.py        breaking-point sweeps
vtf/robustness.py   paraphrase and distortion consistency
vtf/mutation.py     mutation testing of the gate
vtf/findings.py     FINDINGS.md generator
app.py              Streamlit demo
tests/              70 tests
```

## Adding a family

Write a generator `(rng, difficulty, overrides) -> dict(image, question, answer, ...)` and a verifier `(image, params, task) -> (derived_answer, details)`, then decorate the generator with `@register(name, description, verifier)`. The gate, export, evaluation, consistency checks and UI pick it up automatically. Add an image mutation to `vtf/mutation.py` so the mutation report covers the new family.
