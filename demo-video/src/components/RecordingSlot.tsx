import React from "react";
import { Video } from "@remotion/media";
import { AbsoluteFill, staticFile, useVideoConfig } from "remotion";
import { RecordingSlotConfig } from "../config";
import { THEME } from "../theme";
import { Caption } from "./Caption";
import { StudioBackground } from "./StudioBackground";

interface RecordingSlotProps {
  slot: RecordingSlotConfig;
}

export const RecordingSlot: React.FC<RecordingSlotProps> = ({ slot }) => {
  const { fps } = useVideoConfig();
  const durationInFrames = slot.durationSec * fps;

  return (
    <AbsoluteFill>
      {slot.hasRecording ? (
        <Video
          src={staticFile(slot.filename)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
          }}
        />
      ) : (
        <AbsoluteFill>
          <StudioBackground showGrid keyLightIntensity={0.18} rimLightIntensity={0.14} />
          <AbsoluteFill
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              padding: "64px 96px 140px 96px",
            }}
          >
            <div
              style={{
                width: "100%",
                height: "100%",
                borderRadius: 20,
                border: `2.5px dashed ${THEME.steelBlue}`,
                backgroundColor: "rgba(10, 22, 42, 0.72)",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                padding: 56,
                textAlign: "center",
                boxShadow: "inset 0 0 60px rgba(91, 155, 213, 0.08)",
              }}
            >
              {/* Top pill badge */}
              <div
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 12,
                  padding: "8px 20px",
                  borderRadius: 999,
                  backgroundColor: "rgba(249, 115, 22, 0.14)",
                  border: `1.5px solid ${THEME.orangeRim}`,
                  marginBottom: 24,
                }}
              >
                <span
                  style={{
                    width: 10,
                    height: 10,
                    borderRadius: "50%",
                    backgroundColor: THEME.orangeRim,
                  }}
                />
                <span
                  style={{
                    fontFamily: THEME.fontMono,
                    fontSize: 18,
                    fontWeight: 600,
                    color: THEME.amber,
                    letterSpacing: "0.08em",
                  }}
                >
                  SCREEN RECORDING SLOT {slot.sceneNumber} &middot; {slot.timeRange} ({slot.durationSec}s)
                </span>
              </div>

              <div
                style={{
                  fontFamily: THEME.fontSans,
                  fontSize: 44,
                  fontWeight: 600,
                  color: THEME.textPrimary,
                  marginBottom: 18,
                  letterSpacing: "-0.015em",
                }}
              >
                {slot.title}
              </div>

              <div
                style={{
                  fontFamily: THEME.fontSans,
                  fontSize: 24,
                  color: THEME.textSecondary,
                  maxWidth: 960,
                  lineHeight: 1.5,
                  marginBottom: 34,
                }}
              >
                {slot.description}
              </div>

              <div
                style={{
                  fontFamily: THEME.fontMono,
                  fontSize: 20,
                  color: THEME.brightBlue,
                  backgroundColor: "rgba(56, 189, 248, 0.1)",
                  border: "1px solid rgba(56, 189, 248, 0.3)",
                  padding: "12px 24px",
                  borderRadius: 10,
                }}
              >
                Drop file at: public/{slot.filename}
              </div>
            </div>
          </AbsoluteFill>
        </AbsoluteFill>
      )}

      <Caption text={slot.caption} durationInFrames={durationInFrames} />
    </AbsoluteFill>
  );
};
