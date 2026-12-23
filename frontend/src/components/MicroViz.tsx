import { useId } from "react";
import { chartPalette } from "../theme";
import type { Theme } from "../theme";
export function Sparkline({
  values,
  theme = "light",
  tone = "normal",
  width = 148,
  height = 46
}: {
  values: number[];
  theme?: Theme;
  tone?: "normal" | "warning" | "critical" | "unknown";
  width?: number;
  height?: number;
}) {
  const uid = useId().replace(/:/g, "");
  const pal = chartPalette(theme);
  if (values.length < 2) return null;

  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = Math.max(max - min, 4);
  const padX = 5;
  const padY = 6;
  const innerW = width - padX * 2;
  const innerH = height - padY * 2;

  const pts = values.map((v, i) => ({
    x: padX + (i / (values.length - 1)) * innerW,
    y: padY + innerH - ((v - min) / span) * innerH
  }));

  const linePath = pts.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(" ");
  const areaPath = `${linePath} L ${pts[pts.length - 1].x.toFixed(1)} ${height - 2} L ${pts[0].x.toFixed(1)} ${height - 2} Z`;
  const last = pts[pts.length - 1];

  const stroke =
    tone === "critical"
      ? pal.crit
      : tone === "warning"
        ? pal.warn
        : tone === "unknown"
          ? pal.unknownFill
          : pal.stroke;

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} className="sparkline" aria-hidden="true">
      <defs>
        <linearGradient id={`sp-${uid}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={stroke} stopOpacity={theme === "dark" ? 0.34 : 0.24} />
          <stop offset="100%" stopColor={stroke} stopOpacity={0} />
        </linearGradient>
      </defs>
      <path d={areaPath} fill={`url(#sp-${uid})`} />
      <path d={linePath} fill="none" stroke={stroke} strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" />
      <circle cx={last.x} cy={last.y} r={5.5} fill={stroke} fillOpacity={0.22} />
      <circle cx={last.x} cy={last.y} r={3} fill={stroke} />
    </svg>
  );
}
export function RingGauge({
  percent,
  theme = "light",
  tone = "normal",
  size = 46
}: {
  percent: number | null;
  theme?: Theme;
  tone?: "normal" | "warning" | "critical";
  size?: number;
}) {
  const pal = chartPalette(theme);
  const clamped = percent === null ? 0 : Math.min(100, Math.max(0, percent));
  const r = 18;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - clamped / 100);
  const stroke = tone === "critical" ? pal.crit : tone === "warning" ? pal.warn : pal.stroke;

  return (
    <svg width={size} height={size} viewBox="0 0 46 46" className="ring-gauge" aria-hidden="true">
      <circle cx="23" cy="23" r={r} fill="none" stroke={pal.grid} strokeWidth="4.2" />
      {percent !== null && (
        <circle
          cx="23"
          cy="23"
          r={r}
          fill="none"
          stroke={stroke}
          strokeWidth="4.2"
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={offset}
          transform="rotate(-90 23 23)"
        />
      )}
    </svg>
  );
}
export function CapsuleMeter({
  percent,
  segments = 16,
  tone = "normal"
}: {
  percent: number;
  segments?: number;
  tone?: "normal" | "warning" | "critical";
}) {
  const filled = Math.round((Math.min(100, Math.max(0, percent)) / 100) * segments);
  return (
    <div className="capsule-meter" aria-hidden="true">
      {Array.from({ length: segments }, (_, i) => (
        <i key={i} className={i < filled ? `on ${tone}` : ""} />
      ))}
    </div>
  );
}
export function RangePills({
  value,
  onChange,
  options,
  ariaLabel = "Time range"
}: {
  value: string;
  onChange: (v: string) => void;
  options: string[];
  ariaLabel?: string;
}) {
  const short = (opt: string) => {
    const m = /(\d+)\s*h/i.exec(opt);
    return m ? `${m[1]}h` : opt;
  };
  return (
    <div className="seg-pills" role="group" aria-label={ariaLabel}>
      {options.map(opt => (
        <button
          key={opt}
          type="button"
          className={value === opt ? "seg-pill on" : "seg-pill"}
          aria-pressed={value === opt}
          onClick={() => onChange(opt)}
        >
          {short(opt)}
        </button>
      ))}
    </div>
  );
}
