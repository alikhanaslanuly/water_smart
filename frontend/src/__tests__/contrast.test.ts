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

const LIGHT_TEXT_PAIRS: [string, string, string][] = [
  ["#293440", "#f3f0e8", "light body text on canvas"],
  ["#293440", "#ffffff", "light body text on card"],
  ["#101720", "#ffffff", "light headings on card"],
  ["#52606e", "#ffffff", "light muted text on card"],
  ["#52606e", "#f3f0e8", "light muted text on canvas"],
  ["#465463", "#ffffff", "light hints and KPI sub-labels"],
  ["#b4172b", "#ffffff", "light error hint"],
  ["#334150", "#ffffff", "light navigation"],
  ["#005f63", "#def2f0", "light mode badge demo and active accent"],
  ["#ffffff", "#101720", "light active pill navigation"],
  ["#005f63", "#ffffff", "light accent link on card"],
  ["#ffffff", "#006469", "light primary button"],
  ["#8c3f00", "#fef0d5", "light warning banner"],
  ["#9e1424", "#fde6e9", "light critical banner"],
  ["#0a6345", "#def4ea", "light normal banner"],
  ["#313f50", "#e7ebf0", "light unknown banner"],
  ["#873d00", "#fde7bf", "light warning pill"],
  ["#ffffff", "#c41b30", "light critical pill"],
  ["#005b60", "#d9f0ee", "light info pill"],
  ["#0a6848", "#d7f3e7", "light online pill"],
  ["#b01629", "#fce0e4", "light offline pill"],
  ["#7d4b00", "#fdf5dd", "light notice"],
  ["#0a6848", "#daf4e8", "light mode badge live"]
];

const DARK_TEXT_PAIRS: [string, string, string][] = [
  ["#cdd7e2", "#0b1117", "dark body text on canvas"],
  ["#cdd7e2", "#121a23", "dark body text on card"],
  ["#f1f5f9", "#121a23", "dark headings on card"],
  ["#8fa3b8", "#121a23", "dark muted text on card"],
  ["#8fa3b8", "#0b1117", "dark muted text on canvas"],
  ["#9cb0c4", "#121a23", "dark hints and KPI sub-labels"],
  ["#ff8fa0", "#121a23", "dark error hint"],
  ["#b8c7d7", "#121a23", "dark navigation"],
  ["#4ae3d0", "#0e2b2f", "dark mode badge demo and active accent"],
  ["#06181a", "#2dd4bf", "dark active pill navigation and primary button"],
  ["#38d9c5", "#121a23", "dark accent link on card"],
  ["#fcd273", "#2b1d08", "dark warning banner"],
  ["#ffa3b0", "#321118", "dark critical banner"],
  ["#78ecc1", "#0c2820", "dark normal banner"],
  ["#c7d4e2", "#1a2430", "dark unknown banner"],
  ["#fcd273", "#332209", "dark warning pill"],
  ["#ffffff", "#be1631", "dark critical pill"],
  ["#67e8d9", "#0f2e32", "dark info pill"],
  ["#6ee7be", "#0d2b22", "dark online pill"],
  ["#ffa3b0", "#36131b", "dark offline pill"],
  ["#fbd37a", "#2b200a", "dark notice"],
  ["#6ee7be", "#0e2d24", "dark mode badge live"]
];

const NON_TEXT_PAIRS: [string, string, string][] = [
  ["#006469", "#ffffff", "light focus outline on card"],
  ["#006469", "#f3f0e8", "light focus outline on canvas"],
  ["#6e7882", "#ffffff", "light control borders"],
  ["#2dd4bf", "#121a23", "dark focus outline on card"],
  ["#2dd4bf", "#0b1117", "dark focus outline on canvas"],
  ["#5c7288", "#121a23", "dark control borders"]
];

describe("WCAG 2.2 AA contrast (VT-17)", () => {
  it.each([...LIGHT_TEXT_PAIRS, ...DARK_TEXT_PAIRS])("text %s on %s (%s) is at least 4.5:1", (fg, bg) => {
    expect(present(fg)).toBe(true);
    expect(present(bg)).toBe(true);
    expect(ratio(fg, bg)).toBeGreaterThanOrEqual(4.5);
  });

  it.each(NON_TEXT_PAIRS)("non-text %s against %s (%s) is at least 3:1", (fg, bg) => {
    expect(present(fg)).toBe(true);
    expect(present(bg)).toBe(true);
    expect(ratio(fg, bg)).toBeGreaterThanOrEqual(3);
  });

  it("keeps no low-contrast control borders or focus colour", () => {
    expect(css).not.toContain("#cfd8e6");
    expect(css).not.toContain("#dbe2ee");
    expect(css).not.toContain("#9dc6ff");
  });
});
