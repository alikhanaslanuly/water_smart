import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { CRIT_DEFAULT, TANK_MAX_CM, WARN_DEFAULT, makeEvents, makeMeasurements } from "../data";
import { buildChartSeries, yScaleFor } from "../components/LevelChart";
import type { Measurement } from "../types/telemetry";

describe("DIP-38 fixes", () => {
  it("uses 15/20 cm thresholds and 25 cm vessel scale", () => {
    expect(WARN_DEFAULT).toBe(15);
    expect(CRIT_DEFAULT).toBe(20);
    expect(TANK_MAX_CM).toBe(25);
    expect(yScaleFor(CRIT_DEFAULT, 16.4)).toEqual({ max: 25, ticks: [0, 5, 10, 15, 20, 25] });
  });

  it("keeps demo measurements within 0..25 cm and nulls invalid readings", () => {
    const rows = makeMeasurements(Date.parse("2026-12-22T10:00:00Z"));
    const invalid = rows.filter(r => !r.sensorOk);
    const valid = rows.filter(r => r.sensorOk);
    expect(invalid.length).toBeGreaterThan(0);
    for (const r of invalid) expect(r.level).toBeNull();
    for (const r of valid) {
      expect(r.level).not.toBeNull();
      expect(r.level as number).toBeGreaterThanOrEqual(0);
      expect(r.level as number).toBeLessThanOrEqual(TANK_MAX_CM);
    }
    const events = makeEvents(Date.parse("2026-12-22T10:00:00Z"));
    expect(events.some(e => e.description.includes("60 cm") || e.description.includes("75 cm"))).toBe(false);
  });

  it("inserts null line breaks for invalid points and time gaps (VT-07)", () => {
    const base = Date.parse("2026-12-22T10:00:00Z");
    const rows: Measurement[] = [
      { id: 1, timestamp: new Date(base).toISOString(), level: 10, state: "NORMAL", sensorOk: true, seq: 1 },
      { id: 2, timestamp: new Date(base + 5000).toISOString(), level: 11, state: "NORMAL", sensorOk: false, seq: 2 },
      { id: 3, timestamp: new Date(base + 10000).toISOString(), level: 12, state: "NORMAL", sensorOk: true, seq: 3 },
      { id: 4, timestamp: new Date(base + 40000).toISOString(), level: 13, state: "NORMAL", sensorOk: true, seq: 4 }
    ];
    const series = buildChartSeries(rows);
    expect(series.length).toBe(5);
    expect(series[1].level).toBeNull();
    expect(series[3].level).toBeNull();
    expect(series[4].level).toBe(13);
  });

  it("removes 0.0.0.0 bind from vite.config.ts and pins vite >= 6.4.6", () => {
    const viteCfg = readFileSync(new URL("../../vite.config.ts", import.meta.url), "utf8");
    const pkg = JSON.parse(readFileSync(new URL("../../package.json", import.meta.url), "utf8"));
    expect(viteCfg).not.toContain("0.0.0.0");
    expect(pkg.devDependencies.vite).toMatch(/^\^?6\.(4\.[6-9]|[5-9]\.)/);
  });

  it("polls status every 2 seconds and removes hardcoded DeviceStatus metrics", () => {
    const hook = readFileSync(new URL("../useLiveData.ts", import.meta.url), "utf8");
    const devicePage = readFileSync(new URL("../pages/DeviceStatus.tsx", import.meta.url), "utf8");
    expect(hook).toContain("STATUS_INTERVAL_MS = 2000");
    expect(devicePage).not.toContain("99.6%");
    expect(devicePage).not.toContain("v1.0.3");
    expect(devicePage).not.toContain("2.8 s");
    expect(devicePage).not.toContain("Healthy");
  });
});
