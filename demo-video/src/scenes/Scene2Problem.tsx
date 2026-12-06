import React from "react";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Caption } from "../components/Caption";
import { PressureGaugeGraphic } from "../components/HologramVisuals";
import { StudioBackground } from "../components/StudioBackground";
import { THEME } from "../theme";

export const Scene2Problem: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const durationInFrames = 17 * fps; // 510 frames (0:08 - 0:25)

  // Beat 1 (0 - 255): Dashboard & Meter read by AI, one number turns red
  // Beat 2 (255 - 510): Hand-labelled tests are small and leak into training
  const beat1Opacity = interpolate(frame, [0, 16, 240, 265], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const beat2Opacity = interpolate(frame, [255, 280, 495, 510], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // In Beat 1, meter reading turns red at frame 115
  const isError = frame >= 115;
  const errorPulse = isError ? 0.5 + 0.5 * Math.sin((frame - 115) * 0.25) : 0;

  // Scanning beam pulse between inputs and AI reader
  const beamDashOffset = -(frame * 2.2);

  // In Beat 2, leak dots travel from small hand-labelled stack into Training Corpus
  const leakProgress = interpolate(frame, [320, 460], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.25, 0.1, 0.25, 1),
  });

  return (
    <AbsoluteFill>
      <StudioBackground keyLightIntensity={0.22} rimLightIntensity={0.18} />

      {/* BEAT 1: Dashboard + Meter read by AI, one number turns red */}
      <AbsoluteFill
        style={{
          opacity: beat1Opacity,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            width: 1460,
            height: 540,
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            position: "relative",
          }}
        >
          {/* Left column: Dashboard icon + Meter icon */}
          <div style={{ display: "flex", flexDirection: "column", gap: 36, width: 420 }}>
            {/* Dashboard card */}
            <div
              style={{
                backgroundColor: THEME.bgCard,
                border: `1.5px solid ${THEME.borderSubtle}`,
                borderRadius: 16,
                padding: "22px 26px",
              }}
            >
              <div
                style={{
                  fontFamily: THEME.fontMono,
                  fontSize: 14,
                  color: THEME.steelBlue,
                  marginBottom: 14,
                  letterSpacing: "0.06em",
                }}
              >
                DASHBOARD
              </div>
              <svg width="360" height="110" viewBox="0 0 360 110">
                {[38, 62, 92, 54, 78].map((h, i) => (
                  <rect
                    key={i}
                    x={10 + i * 34}
                    y={104 - h}
                    width={22}
                    height={h}
                    rx={3}
                    fill={i === 2 ? THEME.teal : THEME.steelBlue}
                    fillOpacity={0.85}
                  />
                ))}
                <polyline
                  points="200,82 232,64 268,70 304,34 342,42"
                  fill="none"
                  stroke={THEME.amber}
                  strokeWidth={3}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                <circle cx={304} cy={34} r={5} fill={THEME.amber} />
              </svg>
            </div>

            {/* Industrial Meter card */}
            <div
              style={{
                backgroundColor: THEME.bgCard,
                border: `1.5px solid ${isError ? "rgba(239, 68, 68, 0.65)" : THEME.borderSubtle}`,
                borderRadius: 16,
                padding: "18px 26px",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                boxShadow: isError
                  ? `0 0 ${24 + 14 * errorPulse}px rgba(239, 68, 68, 0.28)`
                  : "none",
              }}
            >
              <div>
                <div
                  style={{
                    fontFamily: THEME.fontMono,
                    fontSize: 14,
                    color: THEME.amber,
                    letterSpacing: "0.06em",
                    marginBottom: 8,
                  }}
                >
                  PRESSURE METER
                </div>
                <div
                  style={{
                    fontFamily: THEME.fontMono,
                    fontSize: 28,
                    fontWeight: 600,
                    color: THEME.textPrimary,
                  }}
                >
                  64.2 bar
                </div>
                <div
                  style={{
                    fontFamily: THEME.fontSans,
                    fontSize: 15,
                    color: THEME.textSecondary,
                    marginTop: 4,
                  }}
                >
                  Ground truth
                </div>
              </div>
              <PressureGaugeGraphic needleAngleDeg={42} width={150} height={126} />
            </div>
          </div>

          {/* Center connecting scan lines */}
          <svg
            width="280"
            height="320"
            viewBox="0 0 280 320"
            style={{ flexShrink: 0 }}
          >
            <path
              d="M 10 75 C 120 75, 160 160, 270 160"
              fill="none"
              stroke={THEME.steelBlue}
              strokeWidth={2.5}
              strokeDasharray="8 8"
              strokeDashoffset={beamDashOffset}
            />
            <path
              d="M 10 245 C 120 245, 160 160, 270 160"
              fill="none"
              stroke={isError ? THEME.errorRed : THEME.amber}
              strokeWidth={2.5}
              strokeDasharray="8 8"
              strokeDashoffset={beamDashOffset}
            />
          </svg>

          {/* Right column: AI Vision Reader output card */}
          <div
            style={{
              width: 520,
              backgroundColor: THEME.bgCard,
              border: `1.5px solid ${isError ? THEME.errorRed : THEME.borderGlow}`,
              borderRadius: 18,
              padding: "32px 34px",
              boxShadow: isError
                ? `0 0 ${32 + 16 * errorPulse}px rgba(239, 68, 68, 0.3)`
                : "0 18px 48px rgba(0, 0, 0, 0.45)",
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 14,
                marginBottom: 28,
              }}
            >
              {/* Minimal AI lens icon */}
              <div
                style={{
                  width: 44,
                  height: 44,
                  borderRadius: 12,
                  backgroundColor: "rgba(91, 155, 213, 0.16)",
                  border: `1.5px solid ${THEME.steelBlue}`,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                  <circle cx="12" cy="12" r="8" stroke={THEME.steelBlue} strokeWidth="2" />
                  <circle cx="12" cy="12" r="3" fill={THEME.brightBlue} />
                </svg>
              </div>
              <div>
                <div
                  style={{
                    fontFamily: THEME.fontSans,
                    fontSize: 22,
                    fontWeight: 600,
                    color: THEME.textPrimary,
                  }}
                >
                  Vision Model Output
                </div>
                <div
                  style={{
                    fontFamily: THEME.fontMono,
                    fontSize: 13,
                    color: THEME.textSecondary,
                  }}
                >
                  AUTONOMOUS READING
                </div>
              </div>
            </div>

            {/* Output row 1 */}
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                padding: "16px 20px",
                borderRadius: 10,
                backgroundColor: "rgba(15, 23, 42, 0.72)",
                border: "1px solid rgba(148, 163, 184, 0.18)",
                marginBottom: 18,
              }}
            >
              <span
                style={{
                  fontFamily: THEME.fontSans,
                  fontSize: 20,
                  color: THEME.textSecondary,
                }}
              >
                Peak Category
              </span>
              <span
                style={{
                  fontFamily: THEME.fontMono,
                  fontSize: 24,
                  fontWeight: 600,
                  color: THEME.textPrimary,
                }}
              >
                Q3
              </span>
            </div>

            {/* Output row 2 — turns RED */}
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                padding: "20px 22px",
                borderRadius: 10,
                backgroundColor: isError
                  ? `rgba(239, 68, 68, ${0.14 + 0.08 * errorPulse})`
                  : "rgba(15, 23, 42, 0.72)",
                border: `1.5px solid ${isError ? THEME.errorRed : "rgba(148, 163, 184, 0.18)"}`,
              }}
            >
              <span
                style={{
                  fontFamily: THEME.fontSans,
                  fontSize: 20,
                  color: isError ? "#FCA5A5" : THEME.textSecondary,
                }}
              >
                Pressure Reading
              </span>
              <span
                style={{
                  fontFamily: THEME.fontMono,
                  fontSize: 34,
                  fontWeight: 700,
                  color: isError ? THEME.errorRed : THEME.textPrimary,
                }}
              >
                {isError ? "48.7 bar" : "64.2 bar"}
              </span>
            </div>

            {isError && (
              <div
                style={{
                  marginTop: 18,
                  fontFamily: THEME.fontMono,
                  fontSize: 15,
                  color: "#FCA5A5",
                  letterSpacing: "0.04em",
                }}
              >
                ERROR: OFF BY 15.5 BAR
              </div>
            )}
          </div>
        </div>
      </AbsoluteFill>

      {/* BEAT 2: Hand-labelled tests are small and leak into training */}
      <AbsoluteFill
        style={{
          opacity: beat2Opacity,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            width: 1320,
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          {/* Small static hand-labelled benchmark */}
          <div
            style={{
              width: 440,
              backgroundColor: THEME.bgCard,
              border: `1.5px solid ${THEME.borderSubtle}`,
              borderRadius: 16,
              padding: "32px 34px",
            }}
          >
            <div
              style={{
                fontFamily: THEME.fontMono,
                fontSize: 14,
                color: THEME.steelBlue,
                letterSpacing: "0.08em",
                marginBottom: 14,
              }}
            >
              STATIC BENCHMARK
            </div>
            <div
              style={{
                fontFamily: THEME.fontSans,
                fontSize: 28,
                fontWeight: 600,
                color: THEME.textPrimary,
                marginBottom: 24,
              }}
            >
              Hand-labelled test set
            </div>
            {/* Small grid of fixed cards */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(4, 1fr)",
                gap: 12,
              }}
            >
              {Array.from({ length: 8 }).map((_, i) => (
                <div
                  key={i}
                  style={{
                    height: 46,
                    borderRadius: 8,
                    backgroundColor:
                      i < Math.floor(leakProgress * 8)
                        ? "rgba(249, 115, 22, 0.25)"
                        : "rgba(91, 155, 213, 0.18)",
                    border: `1px solid ${
                      i < Math.floor(leakProgress * 8)
                        ? THEME.orangeRim
                        : "rgba(91, 155, 213, 0.4)"
                    }`,
                  }}
                />
              ))}
            </div>
            <div
              style={{
                marginTop: 20,
                fontFamily: THEME.fontSans,
                fontSize: 17,
                color: THEME.textSecondary,
              }}
            >
              Small, fixed, expensive to maintain
            </div>
          </div>

          {/* Leak arrow animation */}
          <div style={{ width: 260, textAlign: "center" }}>
            <svg width="260" height="80" viewBox="0 0 260 80">
              <line
                x1={16}
                y1={40}
                x2={236}
                y2={40}
                stroke={THEME.orangeRim}
                strokeWidth={3}
                strokeDasharray="10 8"
                strokeDashoffset={-(frame * 2.5)}
              />
              <polygon points="246,40 228,30 228,50" fill={THEME.orangeRim} />
              {[0, 0.33, 0.66].map((offset, idx) => {
                const p = (leakProgress + offset) % 1;
                const cx = 24 + p * 204;
                return (
                  <circle
                    key={idx}
                    cx={cx}
                    cy={40}
                    r={6}
                    fill={THEME.amber}
                  />
                );
              })}
            </svg>
            <div
              style={{
                fontFamily: THEME.fontMono,
                fontSize: 14,
                color: THEME.orangeRim,
                letterSpacing: "0.08em",
              }}
            >
              CONTAMINATION / LEAK
            </div>
          </div>

          {/* Training data pool */}
          <div
            style={{
              width: 460,
              backgroundColor: THEME.bgCard,
              border: `1.5px solid rgba(249, 115, 22, 0.5)`,
              borderRadius: 16,
              padding: "32px 34px",
            }}
          >
            <div
              style={{
                fontFamily: THEME.fontMono,
                fontSize: 14,
                color: THEME.orangeRim,
                letterSpacing: "0.08em",
                marginBottom: 14,
              }}
            >
              MODEL TRAINING DATA
            </div>
            <div
              style={{
                fontFamily: THEME.fontSans,
                fontSize: 28,
                fontWeight: 600,
                color: THEME.textPrimary,
                marginBottom: 24,
              }}
            >
              Memorized answers
            </div>
            <div
              style={{
                height: 104,
                borderRadius: 12,
                backgroundColor: "rgba(249, 115, 22, 0.12)",
                border: "1px dashed rgba(249, 115, 22, 0.5)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontFamily: THEME.fontMono,
                fontSize: 18,
                color: THEME.amber,
              }}
            >
              Static questions lose signal
            </div>
            <div
              style={{
                marginTop: 20,
                fontFamily: THEME.fontSans,
                fontSize: 17,
                color: THEME.textSecondary,
              }}
            >
              Scores rise without real visual reading
            </div>
          </div>
        </div>
      </AbsoluteFill>

      <Caption
        text="AI misreads charts and meters. Hand-labelled tests are small and leak into training."
        durationInFrames={durationInFrames}
      />
    </AbsoluteFill>
  );
};
