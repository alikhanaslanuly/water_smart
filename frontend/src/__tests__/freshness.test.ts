import { describe, expect, it } from "vitest";
import { assess, OFFLINE_TIMEOUT_SEC } from "../status";
import { fmtAge } from "../format";
import type { StatusResponse } from "../types/telemetry";

const T0 = Date.parse("2026-10-22T10:00:01Z");

const base: StatusResponse = {
  device_id: "esp32-001",
  state: "NORMAL",
  level_cm: 12.4,
  last_valid_at: "2026-10-22T10:00:00Z",
  valid_reading_age_sec: 1,
  latest_sensor_ok: true,
  online: true,
  last_seen_at: "2026-10-22T10:00:01Z",
  thresholds: { warning_cm: 15, critical_cm: 20 }
};

const run = (status: StatusResponse | null, secondsAfterFetch = 0, backendDown = false) =>
  assess({ status, fetchedAt: status ? T0 : null, backendDown, nowMs: T0 + secondsAfterFetch * 1000 });

describe("assess (VT-08)", () => {
  it("reports connecting before any response", () => {
    expect(run(null).condition).toBe("connecting");
  });

  it("reports backend_down when no response was ever received", () => {
    expect(assess({ status: null, fetchedAt: null, backendDown: true, nowMs: T0 }).condition).toBe("backend_down");
  });

  it("treats a fresh valid reading from an online device as current", () => {
    const a = run(base);
    expect(a.condition).toBe("current");
    expect(a.isCurrent).toBe(true);
    expect(a.validAgeSec).toBe(1);
  });

  it("keeps ageing the valid reading between polls", () => {
    expect(run(base, 5).validAgeSec).toBe(6);
  });

  it("reports offline and never current when the server says offline", () => {
    const a = run({ ...base, online: false, valid_reading_age_sec: 16 });
    expect(a.condition).toBe("offline");
    expect(a.isCurrent).toBe(false);
    expect(a.validAgeSec).toBe(16);
  });

  it("distinguishes a sensor fault on a connected device from offline", () => {
    const a = run({ ...base, latest_sensor_ok: false, valid_reading_age_sec: 7 });
    expect(a.condition).toBe("sensor_fault");
    expect(a.isCurrent).toBe(false);
  });

  it("reports no_data for NO_DATA state", () => {
    const a = run({ ...base, state: "UNKNOWN", level_cm: null, last_valid_at: null, valid_reading_age_sec: null, latest_sensor_ok: false });
    expect(a.condition).toBe("no_data");
    expect(a.validAgeSec).toBeNull();
  });

  it("reports stale when the valid reading is older than the timeout but contact continues", () => {
    const a = run({ ...base, valid_reading_age_sec: OFFLINE_TIMEOUT_SEC + 1 });
    expect(a.condition).toBe("stale");
    expect(a.isCurrent).toBe(false);
  });

  it("is still current at exactly the timeout", () => {
    expect(run({ ...base, valid_reading_age_sec: OFFLINE_TIMEOUT_SEC }).condition).toBe("current");
  });

  it("reports backend_down when the last poll failed, whatever the cached status says", () => {
    const a = run(base, 2, true);
    expect(a.condition).toBe("backend_down");
    expect(a.isCurrent).toBe(false);
  });

  it("reports backend_down when the cached status is older than the timeout", () => {
    const a = run(base, OFFLINE_TIMEOUT_SEC + 1);
    expect(a.condition).toBe("backend_down");
    expect(a.isCurrent).toBe(false);
  });

  it("falls back to the client clock when the server sends no age", () => {
    const a = assess({ status: { ...base, valid_reading_age_sec: null }, fetchedAt: T0, backendDown: false, nowMs: T0 + 4000 });
    expect(a.validAgeSec).toBe(5);
  });
});

describe("fmtAge", () => {
  it("formats seconds, minutes and hours", () => {
    expect(fmtAge(null)).toBe("—");
    expect(fmtAge(9)).toBe("9 s");
    expect(fmtAge(185)).toBe("3 min 05 s");
    expect(fmtAge(7800)).toBe("2 h 10 min");
  });
});
