Drop your screen recordings here with these exact filenames:

- scene3_cli.mp4              (0:25 - 0:50, 25s) Terminal running python -m vtf generate, rejection log, determinism check
- scene4_browse.mp4           (0:50 - 1:10, 20s) Streamlit Browse tab with images, questions and verifier readings
- scene5_evaluate.mp4         (1:10 - 1:30, 20s) Evaluate tab running Gemini, accuracy grid, failure cases
- scene6_breaking_points.mp4  (1:30 - 1:45, 15s) Breaking points tab with a sweep curve
- scene7_tests.mp4            (1:45 - 1:52, 7s)  Mutation report and pytest passing

Then open src/config.ts, set `hasRecording: true` for each slot you added, and run:
  npx remotion render VeriVisDemo out/verivis-demo-full.mp4
