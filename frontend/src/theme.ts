import { useEffect, useState } from "react";

export type Theme = "light" | "dark";

const STORAGE_KEY = "drainage-theme";

function readInitialTheme(): Theme {
  if (typeof document !== "undefined" && document.documentElement.dataset.theme === "dark") {
    return "dark";
  }
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === "dark" || saved === "light") return saved;
  } catch {
    void 0;
  }
  return "light";
}

export function useTheme() {
  const [theme, setTheme] = useState<Theme>(readInitialTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "dark" ? "#0b1117" : "#f3f0e8");
    try {
      localStorage.setItem(STORAGE_KEY, theme);
    } catch {
      void 0;
    }
  }, [theme]);

  const toggleTheme = () => setTheme(t => (t === "light" ? "dark" : "light"));

  return { theme, setTheme, toggleTheme };
}

export interface ChartPalette {
  grid: string;
  axis: string;
  stroke: string;
  gradTop: string;
  gradTopOpacity: number;
  gradBottomOpacity: number;
  warn: string;
  warnLabel: string;
  warnArea: string;
  warnAreaOpacity: number;
  crit: string;
  critLabel: string;
  critArea: string;
  critAreaOpacity: number;
  tooltipBg: string;
  tooltipBorder: string;
  tooltipInk: string;
  tooltipMuted: string;
  vesselBg: string;
  vesselStroke: string;
  vesselTick: string;
  normalFill: string;
  unknownFill: string;
}

export function chartPalette(theme: Theme): ChartPalette {
  if (theme === "dark") {
    return {
      grid: "#223040",
      axis: "#8fa3b8",
      stroke: "#2dd4bf",
      gradTop: "#2dd4bf",
      gradTopOpacity: 0.28,
      gradBottomOpacity: 0.02,
      warn: "#f59e0b",
      warnLabel: "#fcd273",
      warnArea: "#f59e0b",
      warnAreaOpacity: 0.14,
      crit: "#f43f5e",
      critLabel: "#ffa3b0",
      critArea: "#f43f5e",
      critAreaOpacity: 0.18,
      tooltipBg: "#121a23",
      tooltipBorder: "#324559",
      tooltipInk: "#f1f5f9",
      tooltipMuted: "#8fa3b8",
      vesselBg: "#0d141c",
      vesselStroke: "#2b3c4f",
      vesselTick: "#8fa3b8",
      normalFill: "#2dd4bf",
      unknownFill: "#64748b"
    };
  }
  return {
    grid: "#e3dfd4",
    axis: "#52606e",
    stroke: "#006469",
    gradTop: "#007a80",
    gradTopOpacity: 0.22,
    gradBottomOpacity: 0.02,
    warn: "#c96a00",
    warnLabel: "#8c3f00",
    warnArea: "#f59e0b",
    warnAreaOpacity: 0.14,
    crit: "#c41b30",
    critLabel: "#9e1424",
    critArea: "#e11d48",
    critAreaOpacity: 0.13,
    tooltipBg: "#ffffff",
    tooltipBorder: "#cfc9bc",
    tooltipInk: "#101720",
    tooltipMuted: "#52606e",
    vesselBg: "#f6f4ee",
    vesselStroke: "#cfc9bc",
    vesselTick: "#52606e",
    normalFill: "#00747a",
    unknownFill: "#6e7882"
  };
}
