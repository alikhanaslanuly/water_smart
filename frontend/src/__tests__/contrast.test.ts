import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const channel = (v: number) => {
  const c = v / 255;
  return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
};
const luminance = (hex: string) => {
  const n = parseInt(hex.slice(1), 16);
  return 0.2126 * channel((n >> 16) & 255) + 0.7152 * channel((n >> 8) & 255) + 0.0722 * channel(n & 255);
};
export const ratio = (a: string, b: string) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

const css = readFileSync(new URL("../styles.css", import.meta.url), "utf8").toLowerCase();
const present = (hex: string) => css.includes(hex) || css.includes(hex.replace(/^#(.)\1(.)\2(.)\3$/, "#$1$2$3"));

const TEXT_PAIRS: [string, string, string][] = [
  ["#2b3a55", "#f5f8fc", "body text on page background"],
  ["#2b3a55", "#ffffff", "body text on card"],
  ["#0f1b33", "#ffffff", "headings on card"],
  ["#5a6a82", "#ffffff", "muted text on card"],
  ["#5a6a82", "#f5f8fc", "muted text on page background"],
  ["#4d5d78", "#ffffff", "hints and KPI sub-labels"],
  ["#c0182f", "#ffffff", "error hint"],
  ["#3d4c68", "#ffffff", "navigation"],
  ["#a63f00", "#fff1d6", "warning banner"],
  ["#a1121f", "#ffe5e8", "critical banner"],
  ["#0b6b43", "#e4f8ee", "normal banner"],
  ["#33425c", "#eef1f6", "unknown banner"],
  ["#9a4800", "#ffe6bf", "warning pill"],
  ["#ffffff", "#d62b45", "critical pill"],
  ["#0a58d6", "#dcebff", "info pill"],
  ["#0b7a4a", "#d9f5e7", "online pill"],
  ["#c0182f", "#ffdfe2", "offline pill"],
  ["#8a5a00", "#fff8e6", "notice"],
  ["#0a58d6", "#e6f1ff", "mode badge demo and active navigation"],
  ["#0b7a4a", "#e3f8ee", "mode badge live"]
];

const NON_TEXT_PAIRS: [string, string, string][] = [
  ["#0a58d6", "#ffffff", "focus outline on card"],
  ["#0a58d6", "#f5f8fc", "focus outline on page background"],
  ["#7c8aa3", "#ffffff", "control borders"]
];

describe("WCAG 2.2 AA contrast (VT-17)", () => {
  it.each(TEXT_PAIRS)("text %s on %s (%s) is at least 4.5:1", (fg, bg) => {
    expect(present(fg)).toBe(true);
    expect(present(bg)).toBe(true);
    expect(ratio(fg, bg)).toBeGreaterThanOrEqual(4.5);
  });

  it.each(NON_TEXT_PAIRS)("non-text %s against %s (%s) is at least 3:1", (fg, bg) => {
    expect(present(fg)).toBe(true);
    expect(ratio(fg, bg)).toBeGreaterThanOrEqual(3);
  });

  it("keeps no low-contrast control borders or focus colour", () => {
    expect(css).not.toContain("#cfd8e6");
    expect(css).not.toContain("#dbe2ee");
    expect(css).not.toContain("#9dc6ff");
  });
});
