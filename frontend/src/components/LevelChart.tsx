import { useId } from "react";
import { Area, AreaChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Measurement } from "../types/telemetry";
import { TANK_MAX_CM } from "../data";
import { makeTipProps, xTick } from "../format";
import { chartPalette } from "../theme";
import type { Theme } from "../theme";

export interface ChartPoint {
  t: string;
  level: number | null;
}

export function buildChartSeries(data: Measurement[]): ChartPoint[] {
  if (!data.length) return [];
  const times = data.map(m => Date.parse(m.timestamp));
  const diffs: number[] = [];
  for (let i = 1; i < times.length; i++) {
    const dt = times[i] - times[i - 1];
    if (Number.isFinite(dt) && dt > 0) diffs.push(dt);
  }
  diffs.sort((a, b) => a - b);
  const medianStep = diffs.length ? diffs[Math.floor(diffs.length / 2)] : 5000;
  const gapThreshold = Math.max(15000, medianStep * 1.75);

  const out: ChartPoint[] = [];
  for (let i = 0; i < data.length; i++) {
    const m = data[i];
    if (i > 0) {
      const dt = times[i] - times[i - 1];
      if (Number.isFinite(dt) && dt > gapThreshold) {
        out.push({ t: new Date(times[i - 1] + Math.round(dt / 2)).toISOString(), level: null });
      }
    }
    const level = m.sensorOk && m.level !== null ? m.level : null;
    out.push({ t: m.timestamp, level });
  }
  return out;
}

export function yScaleFor(crit: number, maxLevel = 0): { max: number; ticks: number[] } {
  const top = Math.max(TANK_MAX_CM, Math.ceil((Math.max(crit, maxLevel) + 2) / 5) * 5);
  const step = top <= 30 ? 5 : top <= 60 ? 10 : 20;
  const ticks: number[] = [];
  for (let v = 0; v <= top; v += step) ticks.push(v);
  if (ticks[ticks.length - 1] !== top) ticks.push(top);
  return { max: top, ticks };
}

export function LevelChart({
  data,
  warn,
  crit,
  height = 330,
  theme = "light",
  showLegend = true
}: {
  data: Measurement[];
  warn: number;
  crit: number;
  height?: number;
  theme?: Theme;
  showLegend?: boolean;
}) {
  const uid = useId().replace(/:/g, "");
  const pal = chartPalette(theme);
  const d = buildChartSeries(data);
  if (!d.length) return <div className="chart-empty" style={{ height }}>No readings in the selected range.</div>;
  const numericLevels = d.map(p => p.level).filter((v): v is number => v !== null);
  const maxVal = numericLevels.length ? Math.max(...numericLevels) : 0;
  const scale = yScaleFor(crit, maxVal);
  const last = d[d.length - 1].level;
  const tip = makeTipProps(theme);

  return (
    <div>
      {showLegend && (
        <div className="chart-legend" aria-hidden="true">
          <span>
            <i className="leg-line" />
            Water Level (cm)
          </span>
          <span>
            <i className="leg-dash warn" />
            Warning ({warn} cm)
          </span>
          <span>
            <i className="leg-dash crit" />
            Critical ({crit} cm)
          </span>
        </div>
      )}
      <div
        style={{ height }}
        role="img"
        aria-label={`Water level chart, ${data.length} readings, latest ${last ?? "unavailable"}${last === null ? "" : " cm"}; warning ${warn} cm, critical ${crit} cm`}
      >
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={d} margin={{ top: 10, right: 24, left: 0, bottom: 4 }}>
            <defs>
              <linearGradient id={`lv-${uid}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={pal.gradTop} stopOpacity={pal.gradTopOpacity} />
                <stop offset="100%" stopColor={pal.gradTop} stopOpacity={pal.gradBottomOpacity} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke={pal.grid} strokeDasharray="3 4" vertical={false} />
            <XAxis
              dataKey="t"
              tickFormatter={xTick}
              tick={{ fontSize: 11.5, fill: pal.axis, fontFamily: "var(--font-mono)" }}
              tickLine={false}
              axisLine={{ stroke: pal.grid }}
              minTickGap={38}
              label={{ value: "Time", position: "insideBottom", offset: -2, fontSize: 11.5, fill: pal.axis, fontFamily: "var(--font-mono)" }}
              height={42}
            />
            <YAxis
              domain={[0, scale.max]}
              ticks={scale.ticks}
              tick={{ fontSize: 11.5, fill: pal.axis, fontFamily: "var(--font-mono)" }}
              tickLine={false}
              axisLine={false}
              width={48}
              label={{ value: "Level (cm)", angle: -90, position: "insideLeft", fontSize: 11.5, fill: pal.axis, fontFamily: "var(--font-mono)", dy: 34 }}
            />
            <ReferenceLine
              y={crit}
              stroke={pal.crit}
              strokeWidth={1.5}
              strokeDasharray="6 4"
              label={{ value: `Critical (${crit} cm)`, position: "insideTopLeft", fill: pal.critLabel, fontSize: 11.5 }}
            />
            <ReferenceLine
              y={warn}
              stroke={pal.warn}
              strokeWidth={1.5}
              strokeDasharray="6 4"
              label={{ value: `Warning (${warn} cm)`, position: "insideTopLeft", fill: pal.warnLabel, fontSize: 11.5 }}
            />
            <Tooltip {...tip} />
            <Area
              type="monotone"
              dataKey="level"
              stroke={pal.stroke}
              strokeWidth={2.4}
              fill={`url(#lv-${uid})`}
              dot={false}
              connectNulls={false}
              activeDot={{ r: 5, fill: pal.stroke, stroke: pal.tooltipBg, strokeWidth: 2 }}
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
