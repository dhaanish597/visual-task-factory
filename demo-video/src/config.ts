export type SlotId = "scene3" | "scene4" | "scene5" | "scene6" | "scene7";

export interface RecordingSlotConfig {
  id: SlotId;
  sceneNumber: number;
  timeRange: string;
  startSec: number;
  durationSec: number;
  title: string;
  description: string;
  filename: string;
  caption: string;
  /**
   * Drop your screen recording into `public/recordings/<filename>`
   * and flip `hasRecording` to `true`, then run `npx remotion render VeriVisDemo out/verivis-demo-full.mp4`.
   */
  hasRecording: boolean;
}

export const RECORDING_SLOTS: Record<SlotId, RecordingSlotConfig> = {
  scene3: {
    id: "scene3",
    sceneNumber: 3,
    timeRange: "0:25 - 0:50",
    startSec: 25,
    durationSec: 25,
    title: "CLI Generation, Rejection Log & Determinism Check",
    description:
      "Terminal running `python -m vtf generate`, showing rejected draws redrawn and byte-identical rebuild verification.",
    filename: "recordings/scene3_cli.mp4",
    caption: "Every answer verified from the pixels",
    hasRecording: true,
  },
  scene4: {
    id: "scene4",
    sceneNumber: 4,
    timeRange: "0:50 - 1:10",
    startSec: 50,
    durationSec: 20,
    title: "Streamlit Browse Tab",
    description:
      "Browse tab showing generated images across 8 families and 3 difficulties, with questions and pixel-verifier readings.",
    filename: "recordings/scene4_browse.mp4",
    caption: "8 families, 3 difficulty levels",
    hasRecording: true,
  },
  scene5: {
    id: "scene5",
    sceneNumber: 5,
    timeRange: "1:10 - 1:30",
    startSec: 70,
    durationSec: 20,
    title: "Streamlit Evaluate Tab (Gemini)",
    description:
      "Evaluate tab running Gemini, accuracy grid by family and difficulty, and specific failure cases.",
    filename: "recordings/scene5_evaluate.mp4",
    caption: "Where the model gets it wrong",
    hasRecording: true,
  },
  scene6: {
    id: "scene6",
    sceneNumber: 6,
    timeRange: "1:30 - 1:45",
    startSec: 90,
    durationSec: 15,
    title: "Breaking Points Sweep Curve",
    description:
      "Breaking Points tab displaying the accuracy-vs-difficulty sweep curve and exact collapse point.",
    filename: "recordings/scene6_breaking_points.mp4",
    caption: "Accuracy vs one difficulty knob",
    hasRecording: true,
  },
  scene7: {
    id: "scene7",
    sceneNumber: 7,
    timeRange: "1:45 - 1:52",
    startSec: 105,
    durationSec: 7,
    title: "Mutation Report & Pytest Passing",
    description:
      "Mutation test report confirming corrupted tasks are rejected, plus `pytest -q` passing.",
    filename: "recordings/scene7_tests.mp4",
    caption: "Mutation-tested verifier",
    hasRecording: true,
  },
};

/**
 * Optional voiceover toggle: once you drop the generated WAV files
 * (vo_scene1.wav .. vo_scene8_fit.wav) into `public/audio/voiceover/`,
 * set `ENABLE_LOCAL_VOICEOVER = true` to mix them into the Remotion render.
 */
export const ENABLE_LOCAL_VOICEOVER = false;
