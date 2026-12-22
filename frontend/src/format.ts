import { chartPalette } from "./theme";
import type { Theme } from "./theme";

export const MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
export const p2 = (n: number) => String(n).padStart(2, "0");
export const fmtDate = (v: string | Date) => { const d = new Date(v); return `${MON[d.getMonth()]} ${p2(d.getDate())}, ${d.getFullYear()}`; };
export const fmtHM = (v: string | Date) => { const d = new Date(v); return `${p2(d.getHours())}:${p2(d.getMinutes())}`; };
export const fmtHMS = (v: string | Date) => `${fmtHM(v)}:${p2(new Date(v).getSeconds())}`;
export const fmtFull = (v: string | Date) => `${fmtDate(v)} ${fmtHMS(v)}`;
export const fmtShortDT = (v: string | Date) => `${fmtDate(v)} ${fmtHM(v)}`;
export const fmtTopDate = (d: Date) => `${["Sun","Mon","Tue","Wed","Thu","Fri","Sat"][d.getDay()]}, ${fmtDate(d)}`;
export const cap = (s: string) => s.charAt(0) + s.slice(1).toLowerCase();
export const r1 = (n: number) => Math.round(n * 10) / 10;

export function makeTipProps(theme: Theme, formatter?: (v: number | string) => [string, string]) {
  const pal = chartPalette(theme);
  return {
    contentStyle: {
      borderRadius: 10,
      border: `1px solid ${pal.tooltipBorder}`,
      backgroundColor: pal.tooltipBg,
      color: pal.tooltipInk,
      fontFamily: "var(--font-mono)",
      fontSize: 12,
      boxShadow: "var(--shadow-md)",
      padding: "8px 12px"
    },
    labelStyle: { color: pal.tooltipMuted, marginBottom: 3, fontWeight: 600 },
    itemStyle: { color: pal.tooltipInk, fontWeight: 700, padding: 0 },
    labelFormatter: (v: string) => fmtHM(v),
    formatter: formatter ?? ((v: number | string) => [`${v} cm`, "Level"])
  } as any;
}

export const tipProps = makeTipProps("light");
export const xTick = (v: string) => fmtHM(v);
export const rangeHours = (r: string) => Number(/\d+/.exec(r)?.[0]) || 6;
export const RANGES = ["Last 2 hours", "Last 6 hours", "Last 12 hours"];
export const fmtAge = (sec: number | null) => {
  if (sec === null) return "—";
  const s = Math.max(0, Math.round(sec));
  if (s < 60) return `${s} s`;
  if (s < 3600) return `${Math.floor(s / 60)} min ${p2(s % 60)} s`;
  return `${Math.floor(s / 3600)} h ${p2(Math.floor((s % 3600) / 60))} min`;
};
