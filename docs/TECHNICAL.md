# VeriVis technical explanation

Innodata AI Hackathon 2026, Challenge 02, Track 2 (Visual Problem and Model Evaluation).

## The problem

People now ask AI assistants to read dashboards, business reports and photos of instruments: a bar chart in a quarterly deck, a pressure gauge on a pump, a thermometer dial in a plant. When the assistant misreads one of these, the error looks just as confident as a correct answer, and nobody checks. We wanted to know where vision-language models stop reading these images reliably, and to measure that with answers we can prove are right.

So the image family is charts and gauges. Five of the eight task families are charts or dials (bar_max, bar_value, line_peak, pie_largest, gauge), and a sixth (clock) is the same dial-reading skill. The two shape-scene families (shape_count, spatial) are a controlled perception probe. They separate counting and spatial errors from chart-specific errors.

## Architecture

```
seed -> generator -> image + stated answer -> pixel verifier -> gate -> dataset
                                         (never sees the answer)   |
                                                            reject and redraw
dataset -> model adapters -> parser -> scorer -> accuracy matrix, sweeps, consistency, findings
```

| module | job |
|---|---|
| `vtf/core.py` | Task record, family registry, SHA-256 per-task seeds |
| `vtf/families.py` | seven generators and their pixel verifiers |
| `vtf/gauge.py` | the industrial gauge family |
| `vtf/pipeline.py` | verification gate, dedup, determinism check, export, evaluation, summary |
| `vtf/scoring.py` | answer parsing and tolerance scoring |
| `vtf/models.py` | Gemini, OpenAI-compatible and Anthropic adapters over REST, plus a random baseline |
| `vtf/sweep.py` | breaking-point sweeps |
| `vtf/robustness.py` | paraphrase and distortion consistency, flip rate |
| `vtf/mutation.py` | mutation testing of the gate |
| `vtf/findings.py` | writes `docs/FINDINGS.md` from result files |
| `app.py` | Streamlit demo |

## Design decisions

Seeds. Every task gets its own seed, the first 8 bytes of SHA-256 over `master_seed|family|difficulty|index|attempt`. Python's `hash()` is randomised per process, so it is never used. The same master seed rebuilds the same dataset byte for byte, and every `generate` run checks this by building the dataset twice and comparing image hashes. Sweep points add a salt (`|param=value`) to the difficulty string, so they get their own seed stream and the default stream stays unchanged.

Exact-colour rendering. Marks (bars, lines, slices, shapes, hands, needles) are drawn in exact RGB values with no anti-aliasing, and each colour that matters is unique in the image. That lets the verifiers find marks with an equality mask instead of a fuzzy threshold. Text is anti-aliased, which is fine because no verifier reads text.

Independent verifiers. The generator knows the answer because it chose the data. The verifier gets the image and the calibration in `params` (axis maximum, scale range, colours) but never the answer. It measures bar heights, counts slice pixels, labels connected components, or samples a ring around a dial centre to recover a hand or needle angle. The gauge verifier samples 3,600 points on a ring at 45% of the dial radius, keeps the points that match the needle colour, and takes their circular mean. It then maps that angle onto the 270° scale using the minimum and maximum in params.

Gate tolerance. A numeric answer passes the gate only if the verifier's reading is within half the tolerance the model gets when scored. The rendered image is therefore at least twice as precise as the question asks the model to be. Clock times must agree within 1 minute. Labels and yes/no answers must match exactly.

Redraw, never repair. When a draw is ambiguous (two bars 1 px apart, a spatial referent that is not unique, a duplicate image), the pipeline throws it away and draws again from the next attempt seed. Nobody patches a task by hand. Every rejection and its reason goes into `rejections.json` in the export.

## Validation evidence

All files are in `validation/`.

| check | result | source |
|---|---|---|
| test suite | 70 tests pass | `validation/pytest.log` |
| gate on a 40-per-cell build (seed 7, 960 tasks) | 960 accepted; 38 draws rejected at generation, 2 rejected by the verifier, 13 duplicates; 960/960 byte-identical on rebuild | `validation/generation_report.json` |
| mutation testing (10 per cell, 240 tasks) | 474 of 474 mutants killed; 240 of 240 unmodified controls accepted; no survivors | `validation/mutation_report.md` |

Each task in the mutation run gets two mutants. One swaps the stated answer for a wrong one. The other edits the image so the true answer changes: the tallest bar is repainted shorter than the runner-up, a target bar is cut by 25%, the peak point of a line is deleted, the largest pie slice is recoloured grey, a target shape is erased, the scene is mirrored along the asked axis, the minute hand moves 7 minutes, or the gauge needle moves 3 minor ticks.

Thirty of the kills happen because the verifier could not read the image at all. All 30 are the line_peak "delete the peak point" mutants, and the report counts them in their own column. For every other image mutant, the verifier read a different answer from the pixels. Erasing a shape does not apply when the true count is 0, so that one case is skipped.

No manual fixes were applied to any task or result file.

## Assumptions

- A model that reads the clean synthetic image correctly should also read it after mild JPEG compression, a 60% downscale, or a 0.8 px blur. The answer is verified only on the clean render. The distortions move no marks, so we treat them as answer-preserving. Each variant records this in its `verification` field (`answer_verified_on: clean render`, `photometric_only: true`).
- Paraphrases of a question have the same answer. We wrote three per family by hand, and the seed chooses which one a task gets.
- The random baseline is a fair chance level. It picks a random choice for label and yes/no tasks, and a uniform value within the axis or scale range for numeric tasks.

## Reused components

Pillow draws and encodes images. NumPy handles pixel masks. SciPy `ndimage` does connected-component labelling in the shape verifiers. Streamlit runs the demo, pandas builds its tables, and matplotlib draws the sweep curves. `requests` calls the model APIs, and pytest runs the tests. The pipeline uses no vendor SDKs and no pretrained vision models.

## Model choices

| provider | default model | why |
|---|---|---|
| Google Gemini API | `gemini-3.5-flash` | cheap and fast; Gemini 3 models run with `thinkingLevel: low`, which kept answers correct in spot checks at 2 to 7 s per call |
| OpenAI-compatible API | `gpt-4o-mini` | a second vendor; the base URL is configurable, so local servers that speak the same API also work |
| Anthropic Messages API | `claude-haiku-4-5` | a third vendor at a similar price |
| none | random baseline | chance level for every family and every sweep point |

All calls use temperature 0 and end the prompt with a strict answer-format line.

The committed findings come from a Gemini free-tier key, which allows 20 requests per day per model. `scripts/run_findings_free_tier.sh` therefore gives each job its own model: the eval runs on `gemini-3.8-flash`, the sweep on `gemini-3-flash-preview`, and the consistency run on `gemini-3.5-flash-lite`. The samples are small (18 eval tasks, 16 sweep tasks, 3 consistency tasks), and `docs/FINDINGS.md` prints the sample size next to every number. `scripts/run_findings.sh` runs the full study on one model when a paid key is available. Keys come from environment variables or Streamlit secrets only. Nothing writes them to disk.

Claude Code (Anthropic) was used as a coding assistant while building this repository. No model was used to generate or label task answers.

## Variation strategy

- Difficulty parameters change the task itself, so a harder level means more than a bigger image. Bars go from 4 to 10, with runner-up gaps of 2 to 5% and no gridlines. Lines go from 6 to 12 points with near-tie peaks. Pies go from 3 to 7 slices with the top two within 1 to 2 points. Scenes go from 5 to 34 objects, with smaller shapes and red/orange and blue/purple confusers. Spatial pairs come as close as 10 to 45 px. Clocks lose their numerals. Gauges gain minor ticks, start from non-zero or negative minimums, label only every other major tick, and put the needle between minor ticks.
- Sweeps pin one of these parameters and vary only it: `n_objects`, `gap_pct`, `separation_px`, `minor_per_major`, or clock `numerals`.
- Each family has three paraphrases, chosen by seed.
- Consistency runs add three photometric distortions.
- Absent targets: about 15% of counting questions ask about a colour and shape that is not in the scene, so the true answer is 0.
- Every image is deduplicated by hash across the build. `variation.json` reports each family's answer entropy and most-common-answer share.

## Known limitations

- The images are clean and synthetic. A model's accuracy on them is an upper bound on what it would manage with a photo of a real gauge or a screenshot of a busy dashboard.
- The committed model findings are a small free-tier study spread over three Gemini models. They show where problems appear, but the sample sizes are too small for firm accuracy claims. The full study needs a paid key and `scripts/run_findings.sh`.
- The verifiers rely on exact colours, so they cannot re-verify a distorted image. Distorted variants carry the clean-render verification forward.
- Tolerances are fixed per difficulty. A model that reads a gauge only to the nearest major tick fails hard gauges, and hard is meant to catch exactly that.
