import React from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { THEME } from "../theme";

interface CaptionProps {
  text: string;
  durationInFrames: number;
}

export const Caption: React.FC<CaptionProps> = ({ text, durationInFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const fadeFrames = Math.round(0.35 * fps);
  const opacity = interpolate(
    frame,
    [0, fadeFrames, Math.max(fadeFrames + 1, durationInFrames - fadeFrames), durationInFrames],
    [0, 1, 1, 0],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.bezier(0.22, 1, 0.36, 1),
    }
  );

  const translateY = interpolate(frame, [0, fadeFrames], [12, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });

  return (
    <div
      style={{
        position: "absolute",
        left: 72,
        bottom: 54,
        maxWidth: 1180,
        opacity,
        translate: `0px ${translateY}px`,
        pointerEvents: "none",
        zIndex: 50,
      }}
    >
      <div
        style={{
          display: "inline-block",
          backgroundColor: "rgba(7, 16, 30, 0.78)",
          borderLeft: `4px solid ${THEME.steelBlue}`,
          padding: "14px 24px",
          borderRadius: "6px",
          backdropFilter: "blur(8px)",
          boxShadow: "0 8px 28px rgba(0, 0, 0, 0.45)",
        }}
      >
        <span
          style={{
            color: THEME.textPrimary,
            fontFamily: THEME.fontSans,
            fontSize: 32,
            fontWeight: 500,
            letterSpacing: "-0.01em",
            lineHeight: 1.3,
          }}
        >
          {text}
        </span>
      </div>
    </div>
  );
};
