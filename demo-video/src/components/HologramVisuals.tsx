import React from "react";
import { Easing, interpolate } from "remotion";
import { THEME } from "../theme";

export const BarChartGraphic: React.FC<{
  variant?: "ambiguous" | "clean";
  redrawProgress?: number;
  width?: number;
  height?: number;
}> = ({ variant = "clean", redrawProgress = 1, width = 260, height = 180 }) => {
  // Ambiguous draw has two nearly identical bars (fails verification); clean redraw has clear heights
  const heights =
    variant === "ambiguous" ? [0.78, 0.79, 0.48, 0.62] : [0.44, 0.86, 0.58, 0.71];
  const colors = [THEME.steelBlue, THEME.coral, THEME.teal, THEME.amber];

  return (
    <svg width={width} height={height} viewBox="0 0 260 180">
      {/* Subtle horizontal gridlines */}
      {[36, 72, 108, 144].map((y) => (
        <line
          key={y}
          x1={26}
          y1={y}
          x2={240}
          y2={y}
          stroke="rgba(148, 163, 184, 0.16)"
          strokeWidth={1}
        />
      ))}
      {/* Axes */}
      <line x1={26} y1={22} x2={26} y2={156} stroke="rgba(148, 163, 184, 0.45)" strokeWidth={1.5} />
      <line x1={26} y1={156} x2={242} y2={156} stroke="rgba(148, 163, 184, 0.45)" strokeWidth={1.5} />
      {/* Bars */}
      {heights.map((h, i) => {
        const barH = Math.max(2, h * 124 * redrawProgress);
        const x = 44 + i * 48;
        const y = 156 - barH;
        return (
          <g key={i}>
            <rect
              x={x}
              y={y}
              width={32}
              height={barH}
              rx={4}
              fill={colors[i]}
              fillOpacity={0.92}
            />
          </g>
        );
      })}
    </svg>
  );
};

export const PieChartGraphic: React.FC<{ width?: number; height?: number }> = ({
  width = 220,
  height = 180,
}) => {
  // 4 clean flat slices: steel blue (36%), coral (27%), teal (22%), amber (15%)
  const cx = 110;
  const cy = 90;
  const r = 68;
  const slices = [
    { start: -90, end: 40, color: THEME.steelBlue },
    { start: 40, end: 138, color: THEME.coral },
    { start: 138, end: 216, color: THEME.teal },
    { start: 216, end: 270, color: THEME.amber },
  ];

  const arcPath = (startDeg: number, endDeg: number) => {
    const rad = (d: number) => (d * Math.PI) / 180;
    const x1 = cx + r * Math.cos(rad(startDeg));
    const y1 = cy + r * Math.sin(rad(startDeg));
    const x2 = cx + r * Math.cos(rad(endDeg));
    const y2 = cy + r * Math.sin(rad(endDeg));
    const large = endDeg - startDeg > 180 ? 1 : 0;
    return `M ${cx} ${cy} L ${x1} ${y1} A ${r} ${r} 0 ${large} 1 ${x2} ${y2} Z`;
  };

  return (
    <svg width={width} height={height} viewBox="0 0 220 180">
      {slices.map((s, idx) => (
        <path
          key={idx}
          d={arcPath(s.start, s.end)}
          fill={s.color}
          stroke={THEME.bgDeep}
          strokeWidth={2.5}
        />
      ))}
      <circle cx={cx} cy={cy} r={22} fill={THEME.bgDeep} fillOpacity={0.55} />
    </svg>
  );
};

export const PressureGaugeGraphic: React.FC<{
  needleAngleDeg?: number;
  width?: number;
  height?: number;
}> = ({ needleAngleDeg = 28, width = 220, height = 180 }) => {
  const cx = 110;
  const cy = 96;
  const r = 66;

  // 270-degree industrial gauge sweep from 135 deg to 405 deg
  const ticks = Array.from({ length: 19 }).map((_, i) => {
    const deg = 135 + (i / 18) * 270;
    const rad = (deg * Math.PI) / 180;
    const isMajor = i % 3 === 0;
    const rOuter = r - 4;
    const rInner = isMajor ? r - 17 : r - 11;
    return {
      x1: cx + rInner * Math.cos(rad),
      y1: cy + rInner * Math.sin(rad),
      x2: cx + rOuter * Math.cos(rad),
      y2: cy + rOuter * Math.sin(rad),
      isMajor,
    };
  });

  // Needle angle: 0 deg = straight up (-90 in SVG)
  const needleRad = ((needleAngleDeg - 90) * Math.PI) / 180;
  const nx = cx + (r - 16) * Math.cos(needleRad);
  const ny = cy + (r - 16) * Math.sin(needleRad);

  return (
    <svg width={width} height={height} viewBox="0 0 220 180">
      <circle
        cx={cx}
        cy={cy}
        r={r}
        fill="rgba(10, 22, 42, 0.82)"
        stroke={THEME.steelBlue}
        strokeWidth={3}
      />
      {/* Colored arc zones */}
      <path
        d={`M ${cx + (r - 8) * Math.cos((135 * Math.PI) / 180)} ${cy + (r - 8) * Math.sin((135 * Math.PI) / 180)} A ${r - 8} ${r - 8} 0 1 1 ${cx + (r - 8) * Math.cos((345 * Math.PI) / 180)} ${cy + (r - 8) * Math.sin((345 * Math.PI) / 180)}`}
        fill="none"
        stroke={THEME.teal}
        strokeWidth={4}
        strokeOpacity={0.5}
      />
      <path
        d={`M ${cx + (r - 8) * Math.cos((345 * Math.PI) / 180)} ${cy + (r - 8) * Math.sin((345 * Math.PI) / 180)} A ${r - 8} ${r - 8} 0 0 1 ${cx + (r - 8) * Math.cos((405 * Math.PI) / 180)} ${cy + (r - 8) * Math.sin((405 * Math.PI) / 180)}`}
        fill="none"
        stroke={THEME.amber}
        strokeWidth={4}
        strokeOpacity={0.8}
      />
      {ticks.map((t, idx) => (
        <line
          key={idx}
          x1={t.x1}
          y1={t.y1}
          x2={t.x2}
          y2={t.y2}
          stroke={t.isMajor ? THEME.textPrimary : "rgba(148, 163, 184, 0.55)"}
          strokeWidth={t.isMajor ? 2.2 : 1.2}
        />
      ))}
      <line
        x1={cx}
        y1={cy}
        x2={nx}
        y2={ny}
        stroke={THEME.coral}
        strokeWidth={3.5}
        strokeLinecap="round"
      />
      <circle cx={cx} cy={cy} r={6} fill={THEME.amber} />
      <text
        x={cx}
        y={cy + 36}
        textAnchor="middle"
        fill={THEME.textSecondary}
        fontSize={12}
        fontFamily={THEME.fontMono}
      >
        BAR
      </text>
    </svg>
  );
};

export const AnalogClockGraphic: React.FC<{
  hourAngleDeg?: number;
  minuteAngleDeg?: number;
  width?: number;
  height?: number;
}> = ({ hourAngleDeg = 305, minuteAngleDeg = 60, width = 220, height = 180 }) => {
  const cx = 110;
  const cy = 90;
  const r = 66;

  const hRad = ((hourAngleDeg - 90) * Math.PI) / 180;
  const mRad = ((minuteAngleDeg - 90) * Math.PI) / 180;

  return (
    <svg width={width} height={height} viewBox="0 0 220 180">
      <circle
        cx={cx}
        cy={cy}
        r={r}
        fill="rgba(10, 22, 42, 0.82)"
        stroke={THEME.teal}
        strokeWidth={3}
      />
      {Array.from({ length: 12 }).map((_, i) => {
        const rad = ((i * 30 - 90) * Math.PI) / 180;
        const isQuarter = i % 3 === 0;
        const r1 = isQuarter ? r - 15 : r - 10;
        const r2 = r - 4;
        return (
          <line
            key={i}
            x1={cx + r1 * Math.cos(rad)}
            y1={cy + r1 * Math.sin(rad)}
            x2={cx + r2 * Math.cos(rad)}
            y2={cy + r2 * Math.sin(rad)}
            stroke={isQuarter ? THEME.amber : "rgba(148, 163, 184, 0.65)"}
            strokeWidth={isQuarter ? 2.6 : 1.5}
          />
        );
      })}
      {/* Hour hand */}
      <line
        x1={cx}
        y1={cy}
        x2={cx + 34 * Math.cos(hRad)}
        y2={cy + 34 * Math.sin(hRad)}
        stroke={THEME.steelBlue}
        strokeWidth={4.5}
        strokeLinecap="round"
      />
      {/* Minute hand */}
      <line
        x1={cx}
        y1={cy}
        x2={cx + 48 * Math.cos(mRad)}
        y2={cy + 48 * Math.sin(mRad)}
        stroke={THEME.textPrimary}
        strokeWidth={3}
        strokeLinecap="round"
      />
      <circle cx={cx} cy={cy} r={5} fill={THEME.teal} />
    </svg>
  );
};

export const GreenCheckBadge: React.FC<{
  localFrame: number;
  size?: number;
}> = ({ localFrame, size = 44 }) => {
  if (localFrame < 0) return null;

  const scale = interpolate(localFrame, [0, 10], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.spring({ damping: 14, stiffness: 220 }),
  });

  const opacity = interpolate(localFrame, [0, 6], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        width: size,
        height: size,
        borderRadius: "50%",
        backgroundColor: "rgba(34, 197, 94, 0.16)",
        border: `2px solid ${THEME.greenCheck}`,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        opacity,
        scale: `${scale}`,
        boxShadow: "0 0 18px rgba(34, 197, 94, 0.45)",
      }}
    >
      <svg width={size * 0.56} height={size * 0.56} viewBox="0 0 24 24" fill="none">
        <path
          d="M5 13l4 4L19 7"
          stroke={THEME.greenCheck}
          strokeWidth={3}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
};
