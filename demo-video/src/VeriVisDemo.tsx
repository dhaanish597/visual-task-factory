import React from "react";
import { Audio } from "@remotion/media";
import { AbsoluteFill, Sequence, staticFile, useVideoConfig } from "remotion";
import { RecordingSlot } from "./components/RecordingSlot";
import { ENABLE_LOCAL_VOICEOVER, RECORDING_SLOTS } from "./config";
import { Scene1Intro } from "./scenes/Scene1Intro";
import { Scene2Problem } from "./scenes/Scene2Problem";
import { Scene8Outro } from "./scenes/Scene8Outro";

const VOICEOVER_CLIPS = [
  { file: "audio/voiceover/vo_scene1.wav", startSec: 0, durationSec: 8 },
  { file: "audio/voiceover/vo_scene2.wav", startSec: 8, durationSec: 17 },
  { file: "audio/voiceover/vo_scene3.wav", startSec: 25, durationSec: 25 },
  { file: "audio/voiceover/vo_scene4.wav", startSec: 50, durationSec: 20 },
  { file: "audio/voiceover/vo_scene5.wav", startSec: 70, durationSec: 20 },
  { file: "audio/voiceover/vo_scene6.wav", startSec: 90, durationSec: 15 },
  { file: "audio/voiceover/vo_scene7_fit.wav", startSec: 105, durationSec: 7 },
  { file: "audio/voiceover/vo_scene8_fit.wav", startSec: 112, durationSec: 8 },
];

export const VeriVisDemo: React.FC = () => {
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill style={{ backgroundColor: "#07101E" }}>
      {/* Low-volume calm synth bed across the entire 2:00 demo */}
      <Audio src={staticFile("audio/ambient_synth_120s.wav")} volume={0.18} />

      {/* Optional local voiceover tracks (enable in src/config.ts after dropping WAVs into public/audio/voiceover/) */}
      {ENABLE_LOCAL_VOICEOVER &&
        VOICEOVER_CLIPS.map((clip) => (
          <Sequence
            key={clip.file}
            from={clip.startSec * fps}
            durationInFrames={clip.durationSec * fps}
          >
            <Audio src={staticFile(clip.file)} volume={1.0} />
          </Sequence>
        ))}

      {/* Scene 1: 0:00 - 0:08 Animated intro */}
      <Sequence from={0} durationInFrames={8 * fps} name="Scene 1 - Animated Intro">
        <Scene1Intro />
      </Sequence>

      {/* Scene 2: 0:08 - 0:25 The problem */}
      <Sequence from={8 * fps} durationInFrames={17 * fps} name="Scene 2 - The Problem">
        <Scene2Problem />
      </Sequence>

      {/* Scene 3: 0:25 - 0:50 Screen recording slot */}
      <Sequence from={25 * fps} durationInFrames={25 * fps} name="Scene 3 - CLI Generate">
        <RecordingSlot slot={RECORDING_SLOTS.scene3} />
      </Sequence>

      {/* Scene 4: 0:50 - 1:10 Screen recording slot */}
      <Sequence from={50 * fps} durationInFrames={20 * fps} name="Scene 4 - Browse Tab">
        <RecordingSlot slot={RECORDING_SLOTS.scene4} />
      </Sequence>

      {/* Scene 5: 1:10 - 1:30 Screen recording slot */}
      <Sequence from={70 * fps} durationInFrames={20 * fps} name="Scene 5 - Evaluate Tab">
        <RecordingSlot slot={RECORDING_SLOTS.scene5} />
      </Sequence>

      {/* Scene 6: 1:30 - 1:45 Screen recording slot */}
      <Sequence from={90 * fps} durationInFrames={15 * fps} name="Scene 6 - Breaking Points">
        <RecordingSlot slot={RECORDING_SLOTS.scene6} />
      </Sequence>

      {/* Scene 7: 1:45 - 1:52 Screen recording slot */}
      <Sequence from={105 * fps} durationInFrames={7 * fps} name="Scene 7 - Mutation & Pytest">
        <RecordingSlot slot={RECORDING_SLOTS.scene7} />
      </Sequence>

      {/* Scene 8: 1:52 - 2:00 Animated outro */}
      <Sequence from={112 * fps} durationInFrames={8 * fps} name="Scene 8 - Animated Outro">
        <Scene8Outro />
      </Sequence>
    </AbsoluteFill>
  );
};
