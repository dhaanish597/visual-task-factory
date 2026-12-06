# Visual Task Factory

Submission for the Innodata AI Hackathon 2026, Challenge 02.

Visual Task Factory generates synthetic images with questions about them, checks every answer with an independent pixel-level verifier, and then scores multimodal models against those verified answers. The output shows where a model reads charts, counts and reasons about space correctly, and exactly where it stops doing so.

## What it does

**1. Generates tasks from a seed.** Seven task families, each with three difficulty levels:

| Family | Question | What gets harder |
|---|---|---|
| `bar_max` | Which category has the tallest bar? | 4 to 10 bars, near-ties of 2-4%, gridlines removed |
| `bar_value` | What is the value of bar X? | more bars, no gridlines, tolerance tightens |
| `line_peak` | Which month had the highest value? | 6 to 12 points, a runner-up within a few units |
| `pie_largest` | Which category has the largest share? (legend lookup) | 3 to 7 slices, top two within 1-2% |
| `shape_count` | How many red circles are there? | 5 to 34 objects, smaller shapes, red/orange and blue/purple confusers, absent targets (answer 0) |
| `spatial` | Is the blue square left of the green circle? | separation drops from 120+ px to 10-45 px |
| `clock` | What time does the clock show? | any minute instead of multiples of 5, numerals removed |

Each task gets its own seed derived from the master seed with SHA-256, so the same seed always rebuilds the same dataset byte for byte. The pipeline checks that claim on every run by regenerating the full dataset and comparing image hashes.

**2. Verifies every answer independently.** The generator knows the answer because it picked the data. The verifier never sees that answer. It measures the rendered image and works out its own:

- bar charts: finds each bar by its fill colour and measures pixel height
- line charts: finds the plotted point in each month's column
- pie charts: counts pixels of each slice colour inside the circle
- shape scenes: connected-component labelling, shape classified by how much of its bounding box it fills, centroids for spatial relations
- clocks: samples a ring around the centre to recover each hand's angle

A task ships only when the two answers agree. Numeric reads must agree within half the tolerance the model gets. Draws that come out ambiguous (two bars 1 px apart, a shape that isn't unique, a duplicate image) get rejected and redrawn, and the rejection log ships with the dataset.

**3. Evaluates models.** Adapters for Gemini, OpenAI-compatible APIs and Anthropic, all over plain REST, plus a random baseline that needs no key. Each answer type has its own parser: labels, integers, numbers with tolerance, yes/no, and clock times with wrap-around tolerance. Results come back as a family × difficulty accuracy matrix with every failure and the raw model response listed.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py                       # web demo

python -m vtf families                     # list task families
python -m vtf generate --per-cell 20 --seed 7 --out dataset.zip
GEMINI_API_KEY=... python -m vtf eval --per-cell 10 --provider gemini --model gemini-2.5-flash --out results/gemini.json
python -m vtf eval --per-cell 10 --provider baseline --out results/baseline_random.json
pytest -q
```

The dataset zip contains `tasks.jsonl` (question, answer, tolerance, generation params, verifier readings, image hash), the PNGs, `variation.json` and `rejections.json`.

## Numbers from a 840-task build (seed 2026, 40 per cell)

- 840/840 tasks verified, 840/840 byte-identical on rebuild, 100% unique images
- 50 draws rejected and redrawn: 35 ambiguous at generation, 3 by the verifier, 12 duplicates
- random baseline: 13-19% overall, so the tasks can't be guessed

## Layout

```
vtf/core.py       Task record, registry, seeding
vtf/families.py   7 generators + their pixel verifiers
vtf/pipeline.py   verification gate, variation and determinism report, export, evaluation
vtf/scoring.py    answer parsing and tolerance scoring
vtf/models.py     Gemini / OpenAI / Anthropic / baseline adapters
app.py            Streamlit demo
tests/            33 tests
```

## Adding a family

Write a generator `(rng, difficulty) -> dict(image, question, answer, ...)` and a verifier `(image, params, task) -> (derived_answer, details)`, then decorate the generator with `@register(name, description, verifier)`. The gate, export, evaluation and UI pick it up automatically.
