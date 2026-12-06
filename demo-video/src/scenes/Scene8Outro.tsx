import React, { useMemo } from "react";
import { Audio } from "@remotion/media";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Caption } from "../components/Caption";
import { StudioBackground } from "../components/StudioBackground";
import { THEME } from "../theme";

// Lightweight deterministic miniature tile SVG so hundreds of tiles render fast & crisp
const MiniTile: React.FC<{ kind: number; seed: number }> = ({ kind, seed }) => {
  const palette = [THEME.steelBlue, THEME.coral, THEME.teal, THEME.amber];
  const c0 = palette[seed % 4];
  const c1 = palette[(seed + 1) % 4];
  const c2 = palette[(seed + 2) % 4];
  const c3 = palette[(seed + 3) % 4];

  return (
    <div
      style={{
        width: 112,
        height: 82,
        borderRadius: 8,
        backgroundColor: "rgba(13, 26, 47, 0.88)",
        border: "1px solid rgba(91, 155, 213, 0.28)",
        position: "relative",
        overflow: "hidden",
        flexShrink: 0,
      }}
    >
      <svg width="112" height="82" viewBox="0 0 112 82">
        {kind === 0 && (
          /* Bar chart */
          <g>
            {[0, 1, 2, 3].map((b) => {
              const h = 16 + (((seed * 17 + b * 29) % 42));
              return (
                <rect
                  key={b}
                  x={14 + b * 22}
                  y={68 - h}
                  width={14}
                  height={h}
                  rx={2}
                  fill={palette[(seed + b) % 4]}
                />
              );
            })}
          </g>
        )}
        {kind === 1 && (
          /* Pie chart */
          <g transform="translate(54, 42)">
            <circle r={24} fill={c0} />
            <path d="M 0 0 L 0 -24 A 24 24 0 0 1 22 9 Z" fill={c1} />
            <path d="M 0 0 L 22 9 A 24 24 0 0 1 -16 18 Z" fill={c2} />
            <circle r={7} fill={THEME.bgDeep} />
          </g>
        )}
        {kind === 2 && (
          /* Pressure gauge */
          <g transform="translate(54, 44)">
            <circle r={24} fill="none" stroke={c0} strokeWidth={2.5} />
            <path d="M -18 14 A 21 21 0 1 1 18 14" fill="none" stroke={c2} strokeWidth={2} />
            <line
              x1={0}
              y1={0}
              x2={16 * Math.cos(((seed * 37) % 240 - 210) * (Math.PI / 180))}
              y2={16 * Math.sin(((seed * 37) % 240 - 210) * (Math.PI / 180))}
              stroke={THEME.coral}
              strokeWidth={2.5}
              strokeLinecap="round"
            />
            <circle r={3} fill={THEME.amber} />
          </g>
        )}
        {kind === 3 && (
          /* Analog clock */
          <g transform="translate(54, 42)">
            <circle r={23} fill="none" stroke={THEME.teal} strokeWidth={2.2} />
            <line
              x1={0}
              y1={0}
              x2={11 * Math.cos((seed * 43 * Math.PI) / 180)}
              y2={11 * Math.sin((seed * 43 * Math.PI) / 180)}
              stroke={THEME.steelBlue}
              strokeWidth={2.6}
              strokeLinecap="round"
            />
            <line
              x1={0}
              y1={0}
              x2={16 * Math.cos((seed * 91 * Math.PI) / 180)}
              y2={16 * Math.sin((seed * 91 * Math.PI) / 180)}
              stroke={THEME.textPrimary}
              strokeWidth={1.8}
              strokeLinecap="round"
            />
          </g>
        )}
        {kind === 4 && (
          /* Shape grid */
          <g>
            {[0, 1, 2, 3, 4, 5].map((s) => {
              const cx = 24 + (s % 3) * 30;
              const cy = 26 + Math.floor(s / 3) * 30;
              const col = palette[(seed + s) % 4];
              return s % 2 === 0 ? (
                <circle key={s} cx={cx} cy={cy} r={8} fill={col} />
              ) : (
                <rect key={s} x={cx - 7} y={cy - 7} width={14} height={14} rx={2} fill={col} />
              );
            })}
          </g>
        )}
        {kind === 5 && (
          /* Line chart */
          <polyline
            points={`14,${58 - (seed % 18)} 34,${30 + (seed % 20)} 56,${48 - (seed % 22)} 76,${22 + (seed % 14)} 96,${36 + (seed % 18)}`}
            fill="none"
            stroke={c3}
            strokeWidth={2.5}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        )}
      </svg>

      {/* Green check tag on every tile */}
      <div
        style={{
          position: "absolute",
          top: 5,
          right: 5,
          width: 17,
          height: 17,
          borderRadius: "50%",
          backgroundColor: "rgba(34, 197, 94, 0.22)",
          border: `1.5px solid ${THEME.greenCheck}`,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <svg width="10" height="10" viewBox="0 0 24 24" fill="none">
          <path
            d="M5 13l4 4L19 7"
            stroke={THEME.greenCheck}
            strokeWidth={3.5}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>
    </div>
  );
};

export const Scene8Outro: React.FC<{ standalone?: boolean }> = ({
  standalone = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const durationInFrames = 8 * fps; // 240 frames (1:52 - 2:00)

  // Camera pulls back smoothly to reveal the massive wall of verified tasks
  const scale = interpolate(frame, [0, durationInFrames], [1.28, 0.64], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });

  // Gentle continuous stream motion
  const streamX = interpolate(frame, [0, durationInFrames], [0, -260], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const streamY = interpolate(frame, [0, durationInFrames], [0, -140], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Fade to black at the end (last 1.4s)
  const fadeToBlack = interpolate(
    frame,
    [durationInFrames - 42, durationInFrames],
    [0, 1],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.bezier(0.4, 0, 1, 1),
    }
  );

  // Build 18 rows x 24 columns = 432 crisp streaming verified tiles
  const rows = useMemo(() => {
    const rCount = 18;
    const cCount = 24;
    return Array.from({ length: rCount }).map((_, r) =>
      Array.from({ length: cCount }).map((__, c) => ({
        id: `${r}-${c}`,
        kind: (r * 7 + c * 3) % 6,
        seed: r * 31 + c * 13 + 7,
      }))
    );
  }, []);

  return (
    <AbsoluteFill>
      <StudioBackground showGrid={false} keyLightIntensity={0.2} rimLightIntensity={0.18} />

      {/* Massive streaming grid of verified tasks */}
      <AbsoluteFill
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            scale: `${scale}`,
            translate: `${streamX}px ${streamY}px`,
            display: "flex",
            flexDirection: "column",
            gap: 14,
            opacity: 0.9,
          }}
        >
          {rows.map((row, rIdx) => (
            <div
              key={rIdx}
              style={{
                display: "flex",
                gap: 14,
                // Subtle alternating row horizontal drift
                translate: `${(rIdx % 2 === 0 ? 1 : -1) * (frame * 0.6)}px 0px`,
              }}
            >
              {row.map((tile) => (
                <MiniTile key={tile.id} kind={tile.kind} seed={tile.seed} />
              ))}
            </div>
          ))}
        </div>
      </AbsoluteFill>

      {/* Soft vignette to keep bottom-left caption readable */}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse 75% 70% at 50% 48%, rgba(7, 16, 30, 0.05) 35%, rgba(7, 16, 30, 0.85) 100%)",
          pointerEvents: "none",
        }}
      />

      {standalone && (
        <Audio
          src={staticFile("audio/ambient_synth_120s.wav")}
          trimBefore={112 * fps}
          volume={0.35}
        />
      )}

      <Caption
        text="VeriVis. Built for the Innodata AI Hackathon."
        durationInFrames={durationInFrames - 18}
      />

      {/* Final fade to black */}
      <AbsoluteFill
        style={{
          backgroundColor: "#000000",
          opacity: fadeToBlack,
          pointerEvents: "none",
          zIndex: 60,
        }}
      />
    </AbsoluteFill>
  );
};
