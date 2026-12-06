import React from "react";
import { Audio } from "@remotion/media";
import {
  AbsoluteFill,
  Easing,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Caption } from "../components/Caption";
import {
  AnalogClockGraphic,
  BarChartGraphic,
  GreenCheckBadge,
  PieChartGraphic,
  PressureGaugeGraphic,
} from "../components/HologramVisuals";
import { StudioBackground } from "../components/StudioBackground";
import { THEME } from "../theme";

interface HoloCardProps {
  title: string;
  accent: string;
  x: number;
  y: number;
  floatPhase: number;
  scanStart: number;
  scanEnd: number;
  checkFrame: number;
  rejectFlash?: { start: number; dissolveEnd: number; redrawEnd: number };
  children: React.ReactNode;
}

const HoloCard: React.FC<HoloCardProps> = ({
  title,
  accent,
  x,
  y,
  floatPhase,
  scanStart,
  scanEnd,
  checkFrame,
  rejectFlash,
  children,
}) => {
  const frame = useCurrentFrame();

  const floatY = Math.sin(frame * 0.055 + floatPhase) * 7;

  // Entry fade
  const entryOpacity = interpolate(frame, [0, 18], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Scanning laser sweep
  const scanActive = frame >= scanStart && frame <= scanEnd;
  const scanProgress = interpolate(frame, [scanStart, scanEnd], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Optional orange reject -> dissolve -> redraw cycle (for Bar Chart)
  let cardOpacity = entryOpacity;
  let borderColor = `${accent}66`;
  let boxShadow = `0 18px 46px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255,255,255,0.08)`;
  let orangeOverlay = 0;

  if (rejectFlash) {
    const { start, dissolveEnd, redrawEnd } = rejectFlash;
    if (frame >= start && frame < dissolveEnd) {
      const flashPulse = Math.sin((frame - start) * 0.6) * 0.5 + 0.5;
      orangeOverlay = 0.25 + 0.25 * flashPulse;
      borderColor = THEME.orangeRim;
      boxShadow = `0 0 36px rgba(249, 115, 22, 0.55), inset 0 0 24px rgba(249, 115, 22, 0.28)`;
      if (frame > start + 22) {
        cardOpacity = interpolate(frame, [start + 22, dissolveEnd], [1, 0.08], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
      }
    } else if (frame >= dissolveEnd && frame <= redrawEnd) {
      cardOpacity = interpolate(frame, [dissolveEnd, redrawEnd], [0.08, 1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
        easing: Easing.bezier(0.16, 1, 0.3, 1),
      });
    }
  }

  const isVerified = frame >= checkFrame;
  if (isVerified) {
    borderColor = "rgba(34, 197, 94, 0.65)";
    boxShadow = `0 18px 46px rgba(0, 0, 0, 0.45), 0 0 24px rgba(34, 197, 94, 0.16)`;
  }

  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        width: 340,
        height: 248,
        translate: `0px ${floatY}px`,
        opacity: cardOpacity,
      }}
    >
      <div
        style={{
          width: "100%",
          height: "100%",
          borderRadius: 16,
          backgroundColor: THEME.bgCard,
          border: `1.5px solid ${borderColor}`,
          boxShadow,
          position: "relative",
          overflow: "hidden",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          paddingTop: 18,
        }}
      >
        {/* Subtle top hologram label */}
        <div
          style={{
            position: "absolute",
            top: 14,
            left: 18,
            fontFamily: THEME.fontMono,
            fontSize: 13,
            letterSpacing: "0.08em",
            textTransform: "uppercase",
            color: THEME.textSecondary,
          }}
        >
          {title}
        </div>

        {/* Visual */}
        <div style={{ marginTop: 10 }}>{children}</div>

        {/* Orange reject overlay */}
        {orangeOverlay > 0 && (
          <div
            style={{
              position: "absolute",
              inset: 0,
              backgroundColor: `rgba(249, 115, 22, ${orangeOverlay})`,
              pointerEvents: "none",
            }}
          />
        )}

        {/* Thin scanning line */}
        {scanActive && (
          <div
            style={{
              position: "absolute",
              left: 0,
              right: 0,
              top: `${scanProgress * 100}%`,
              height: 2,
              backgroundColor: THEME.brightBlue,
              boxShadow: `0 0 14px 3px rgba(56, 189, 248, 0.85)`,
              pointerEvents: "none",
            }}
          />
        )}
      </div>

      {/* Small green check beside card */}
      <div style={{ position: "absolute", top: -14, right: -14 }}>
        <GreenCheckBadge localFrame={frame - checkFrame} size={42} />
      </div>
    </div>
  );
};

export const Scene1Intro: React.FC<{ standalone?: boolean }> = ({
  standalone = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const durationInFrames = 8 * fps; // 240 frames

  // Slow push-in across 8 seconds
  const cameraScale = interpolate(frame, [0, durationInFrames], [1.0, 1.075], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.25, 0.1, 0.25, 1),
  });

  // Bar chart dissolves at frame 102 and redraws between 104 and 136
  const isBarRedrawn = frame >= 104;
  const barRedrawProgress = isBarRedrawn
    ? interpolate(frame, [104, 134], [0, 1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
        easing: Easing.bezier(0.16, 1, 0.3, 1),
      })
    : 1;

  // Second scan on the redrawn bar chart
  const barScan2Start = 136;
  const barScan2End = 162;

  return (
    <AbsoluteFill>
      <StudioBackground keyLightIntensity={0.28} rimLightIntensity={0.22} />

      {/* Camera push-in container */}
      <AbsoluteFill
        style={{
          scale: `${cameraScale}`,
          transformOrigin: "50% 48%",
        }}
      >
        {/* Top-left: Bar Chart (scans 18-52, flashes orange 54-102, redraws 104-134, rescans 136-162, green check 164) */}
        <HoloCard
          title="bar_max"
          accent={THEME.steelBlue}
          x={520}
          y={195}
          floatPhase={0.2}
          scanStart={isBarRedrawn ? barScan2Start : 18}
          scanEnd={isBarRedrawn ? barScan2End : 52}
          checkFrame={164}
          rejectFlash={{ start: 54, dissolveEnd: 102, redrawEnd: 126 }}
        >
          <BarChartGraphic
            variant={isBarRedrawn ? "clean" : "ambiguous"}
            redrawProgress={barRedrawProgress}
          />
        </HoloCard>

        {/* Top-right: Pie Chart (scans 26-64, green check 66) */}
        <HoloCard
          title="pie_largest"
          accent={THEME.coral}
          x={1060}
          y={195}
          floatPhase={1.8}
          scanStart={26}
          scanEnd={64}
          checkFrame={66}
        >
          <PieChartGraphic />
        </HoloCard>

        {/* Bottom-left: Pressure Gauge (scans 74-112, green check 114) */}
        <HoloCard
          title="gauge"
          accent={THEME.amber}
          x={520}
          y={515}
          floatPhase={3.1}
          scanStart={74}
          scanEnd={112}
          checkFrame={114}
        >
          <PressureGaugeGraphic needleAngleDeg={36} />
        </HoloCard>

        {/* Bottom-right: Analog Clock (scans 118-154, green check 156) */}
        <HoloCard
          title="clock"
          accent={THEME.teal}
          x={1060}
          y={515}
          floatPhase={4.6}
          scanStart={118}
          scanEnd={154}
          checkFrame={156}
        >
          <AnalogClockGraphic hourAngleDeg={308} minuteAngleDeg={72} />
        </HoloCard>
      </AbsoluteFill>

      {/* Soft click SFX on each green check + subtle orange reject blip */}
      <Sequence from={54} durationInFrames={12}>
        <Audio src={staticFile("audio/reject_blip.wav")} volume={0.45} />
      </Sequence>
      {[66, 114, 156, 164].map((checkF) => (
        <Sequence key={checkF} from={checkF} durationInFrames={10}>
          <Audio src={staticFile("audio/check_click.wav")} volume={0.55} />
        </Sequence>
      ))}

      {/* Standalone 8s clip includes its own ambient synth bed */}
      {standalone && (
        <Audio
          src={staticFile("audio/ambient_synth_120s.wav")}
          volume={0.35}
          trimAfter={durationInFrames}
        />
      )}

      <Caption
        text="VeriVis: visual tasks with answers checked twice"
        durationInFrames={durationInFrames}
      />
    </AbsoluteFill>
  );
};
