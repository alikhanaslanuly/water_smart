import { useId } from "react";
import type { DrainState } from "../types/telemetry";
import { TANK_MAX_CM } from "../data";
import { yScaleFor } from "./LevelChart";
import { chartPalette } from "../theme";
import type { Theme } from "../theme";

export function TankGauge({
  level,
  warn,
  crit,
  state,
  theme = "light",
  max = TANK_MAX_CM,
  height = 204
}: {
  level: number | null;
  warn: number;
  crit: number;
  state: DrainState;
  theme?: Theme;
  max?: number;
  height?: number;
}) {
  const uid = useId().replace(/:/g, "");
  const pal = chartPalette(theme);
  const scale = yScaleFor(Math.max(crit, max - 2), level ?? 0);
  const scaleMax = Math.max(max, scale.max);
  const top = 12;
  const h = height - 24;
  const x0 = 30;
  const w = 74;
  const y = (cm: number) => top + h - (Math.min(Math.max(cm, 0), scaleMax) / scaleMax) * h;

  const fill =
    state === "CRITICAL"
      ? pal.crit
      : state === "WARNING"
        ? pal.warn
        : state === "UNKNOWN"
          ? pal.unknownFill
          : pal.normalFill;

  const levelY = level !== null ? y(level) : top + h;
  const fillH = Math.max(0, top + h - levelY);
  const ticks = scale.ticks.filter(v => v <= scaleMax);

  return (
    <svg
      width={150}
      height={height}
      viewBox={`0 0 150 ${height}`}
      role="img"
      aria-label={
        level === null
          ? "Water level gauge unavailable"
          : `Channel depth gauge showing ${level} cm; warning ${warn} cm, critical ${crit} cm`
      }
    >
      <defs>
        <clipPath id={`clip-${uid}`}>
          <rect x={x0 + 2} y={top + 2} width={w - 4} height={h - 4} rx={7} />
        </clipPath>
        <linearGradient id={`fill-${uid}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={fill} stopOpacity={0.55} />
          <stop offset="100%" stopColor={fill} stopOpacity={0.18} />
        </linearGradient>
      </defs>

      {ticks.map(v => {
        const ty = y(v);
        return (
          <g key={v}>
            <line x1={x0 - 5} x2={x0 - 1} y1={ty} y2={ty} stroke={pal.vesselStroke} strokeWidth={1.2} />
            <text
              x={x0 - 8}
              y={ty + 3.5}
              textAnchor="end"
              fontSize={9.5}
              fontFamily="var(--font-mono)"
              fill={pal.vesselTick}
            >
              {v}
            </text>
          </g>
        );
      })}

      <rect
        x={x0}
        y={top}
        width={w}
        height={h}
        rx={9}
        fill={pal.vesselBg}
        stroke={pal.vesselStroke}
        strokeWidth={1.6}
      />

      {ticks
        .filter(v => v > 0 && v < scaleMax)
        .map(v => (
          <line
            key={`g-${v}`}
            x1={x0 + 6}
            x2={x0 + w - 6}
            y1={y(v)}
            y2={y(v)}
            stroke={pal.grid}
            strokeWidth={1}
          />
        ))}

      {level !== null && fillH > 0 && (
        <g clipPath={`url(#clip-${uid})`}>
          <rect x={x0 + 2} y={levelY} width={w - 4} height={fillH} fill={`url(#fill-${uid})`} />
          <path
            className="gauge-wave"
            d={`M ${x0 - 6} ${levelY} Q ${x0 + 18} ${levelY - 3.5} ${x0 + 42} ${levelY} T ${x0 + 92} ${levelY} L ${x0 + 92} ${levelY + 8} L ${x0 - 6} ${levelY + 8} Z`}
            fill={fill}
            fillOpacity={0.28}
          />
          <line x1={x0 + 2} x2={x0 + w - 2} y1={levelY} y2={levelY} stroke={fill} strokeWidth={2} />
        </g>
      )}

      <line
        x1={x0 - 2}
        x2={x0 + w + 5}
        y1={y(crit)}
        y2={y(crit)}
        stroke={pal.crit}
        strokeWidth={1.4}
        strokeDasharray="4 3"
      />
      <text
        x={x0 + w + 8}
        y={y(crit) + 3.5}
        fontSize={10}
        fontWeight={700}
        fontFamily="var(--font-mono)"
        fill={pal.critLabel}
      >
        C {crit}
      </text>

      <line
        x1={x0 - 2}
        x2={x0 + w + 5}
        y1={y(warn)}
        y2={y(warn)}
        stroke={pal.warn}
        strokeWidth={1.4}
        strokeDasharray="4 3"
      />
      <text
        x={x0 + w + 8}
        y={y(warn) + 3.5}
        fontSize={10}
        fontWeight={700}
        fontFamily="var(--font-mono)"
        fill={pal.warnLabel}
      >
        W {warn}
      </text>

      <rect
        x={x0 + 9}
        y={top + h - 30}
        width={w - 18}
        height={22}
        rx={6}
        fill={pal.tooltipBg}
        stroke={pal.tooltipBorder}
        strokeWidth={1}
      />
      <text
        x={x0 + w / 2}
        y={top + h - 15}
        textAnchor="middle"
        fontSize={11.5}
        fontWeight={700}
        fontFamily="var(--font-mono)"
        fill={pal.tooltipInk}
      >
        {level !== null ? `${level} cm` : "—"}
      </text>
    </svg>
  );
}
