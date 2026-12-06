# VeriVis Demo Video Voiceover Script (2:00, ~280 words)

Tone: plain, calm student engineer explaining their own work. Short sentences, no hype words, no em dashes. Replace `[NUMBER FROM APP]` with the live value shown on screen when recording or re-voicing.

## Scene 1 (0:00 - 0:08) | Animated intro
Caption: `VeriVis: visual tasks with answers checked twice`

This is VeriVis. It builds visual tasks for AI models, and checks every answer twice from pixels.

## Scene 2 (0:08 - 0:25) | The problem
Caption: `AI misreads charts and meters. Hand-labelled tests are small and leak into training.`

Vision models are now used to read charts, dashboards, and industrial meters. When they misread one number, the whole output fails. Most benchmarks are labelled by hand. They stay small, they go stale, and they leak into training data.

## Scene 3 (0:25 - 0:50) | Screen recording: CLI generate, rejection log, determinism check
Caption: `Every answer verified from the pixels`

VeriVis generates tasks from a single seed. Here I run the generator from the terminal. Each image is rendered, then an independent pixel verifier measures bar heights, slice areas, needle angles, or object blobs to work out its own answer. If both answers disagree, or a draw looks ambiguous, it is rejected, logged, and redrawn. The same seed rebuilds byte identical images.

## Scene 4 (0:50 - 1:10) | Screen recording: Streamlit Browse tab
Caption: `8 families, 3 difficulty levels`

In the Browse tab, we can inspect the generated tasks. There are eight task families across three difficulty levels: bar, line, and pie charts, pressure gauges, analog clocks, and coloured shape scenes. Next to each image, you see the question, the expected answer, and the verifier reading.

## Scene 5 (1:10 - 1:30) | Screen recording: Evaluate tab (Gemini)
Caption: `Where the model gets it wrong`

Next, I run Gemini in the Evaluate tab. On this 18-task run, gemini-3.1-flash-lite scores 82 percent, and the grid breaks that down by family and difficulty. Below the grid, we can inspect exact failure cases, and check whether answers hold up under paraphrased questions or distorted images.

## Scene 6 (1:30 - 1:45) | Screen recording: Breaking points tab
Caption: `Accuracy vs one difficulty knob`

Instead of one fixed score, the Breaking Points tab varies one difficulty parameter at a time. Here we sweep the number of objects in a counting scene. In this small run, the model stayed at 100 percent all the way to 32 objects, so the breaking point lies beyond this range.

## Scene 7 (1:45 - 1:52) | Screen recording: Mutation report and pytest
Caption: `Mutation-tested verifier`

To verify the verifier itself, mutation tests corrupt tasks and confirm every broken task gets rejected.

## Scene 8 (1:52 - 2:00) | Animated outro
Caption: `VeriVis. Built for the Innodata AI Hackathon.`

VeriVis generates fresh, verified visual tasks on demand, so benchmarks stay honest. Built for the Innodata AI Hackathon.
