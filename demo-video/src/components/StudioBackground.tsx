import React from "react";
import { AbsoluteFill } from "remotion";
import { THEME } from "../theme";

interface StudioBackgroundProps {
  showGrid?: boolean;
  keyLightIntensity?: number;
  rimLightIntensity?: number;
}

export const StudioBackground: React.FC<StudioBackgroundProps> = ({
  showGrid = true,
  keyLightIntensity = 0.24,
  rimLightIntensity = 0.2,
}) => {
  return (
    <AbsoluteFill
      style={{
        backgroundColor: THEME.bgDeep,
        backgroundImage: [
          `radial-gradient(ellipse 68% 58% at 18% 14%, rgba(91, 155, 213, ${keyLightIntensity}) 0%, rgba(91, 155, 213, 0) 70%)`,
          `radial-gradient(ellipse 60% 52% at 86% 84%, rgba(249, 115, 22, ${rimLightIntensity}) 0%, rgba(249, 115, 22, 0) 68%)`,
          `linear-gradient(180deg, #060D19 0%, #0A1628 55%, #07101E 100%)`,
        ].join(", "),
      }}
    >
      {showGrid && (
        <svg
          width="1920"
          height="1080"
          viewBox="0 0 1920 1080"
          style={{ position: "absolute", inset: 0, opacity: 0.16 }}
        >
          <defs>
            <linearGradient id="floorFade" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#5B9BD5" stopOpacity="0" />
              <stop offset="45%" stopColor="#5B9BD5" stopOpacity="0.45" />
              <stop offset="100%" stopColor="#F97316" stopOpacity="0.25" />
            </linearGradient>
          </defs>
          {/* Subtle architectural studio grid */}
          {Array.from({ length: 17 }).map((_, i) => {
            const x = i * 120;
            return (
              <line
                key={`v-${i}`}
                x1={x}
                y1={0}
                x2={x}
                y2={1080}
                stroke="url(#floorFade)"
                strokeWidth={1}
              />
            );
          })}
          {Array.from({ length: 10 }).map((_, i) => {
            const y = i * 120;
            return (
              <line
                key={`h-${i}`}
                x1={0}
                y1={y}
                x2={1920}
                y2={y}
                stroke="url(#floorFade)"
                strokeWidth={1}
              />
            );
          })}
        </svg>
      )}
    </AbsoluteFill>
  );
};
