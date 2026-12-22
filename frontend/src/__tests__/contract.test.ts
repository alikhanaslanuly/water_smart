import { describe, expect, it } from "vitest";
import { parseDevices, parseEvents, parseMeasurements, parseStatus } from "../services/api";

const okStatus = {
  device_id: "esp32-001",
  state: "NORMAL",
  level_cm: 12.4,
  last_valid_at: "2026-10-22T10:00:00Z",
  valid_reading_age_sec: 1,
  latest_sensor_ok: true,
  online: true,
  last_seen_at: "2026-10-22T10:00:01Z",
  thresholds: { warning_cm: 15, critical_cm: 20 },
  trend: { rate_cm_per_min: 0, eta_to_critical_sec: null, unavailable_reason: "Water level is not rising" },
  pump: { mode: "simulated", state: "OFF", reason: "Water level is within normal range" }
};

describe("parseStatus (VT-06)", () => {
  it("accepts the documented v1.1 sample with pump and trend reason", () => {
    const s = parseStatus(okStatus);
    expect(s.level_cm).toBe(12.4);
    expect(s.last_valid_at).toBe("2026-10-22T10:00:00Z");
    expect(s.last_seen_at).toBe("2026-10-22T10:00:01Z");
    expect(s.latest_sensor_ok).toBe(true);
    expect(s.thresholds).toEqual({ warning_cm: 15, critical_cm: 20 });
    expect(s.trend?.unavailable_reason).toBe("Water level is not rising");
    expect(s.pump).toEqual({ mode: "simulated", state: "OFF", reason: "Water level is within normal range" });
  });

  it("preserves NO_DATA as NO_DATA and never turns a missing level into zero", () => {
    const s = parseStatus({
      ...okStatus,
      state: "NO_DATA",
      level_cm: null,
      last_valid_at: null,
      valid_reading_age_sec: null,
      latest_sensor_ok: false,
      pump: { mode: "simulated", state: "INHIBITED", reason: "No valid reading" }
    });
    expect(s.state).toBe("NO_DATA");
    expect(s.level_cm).toBeNull();
    expect(s.last_valid_at).toBeNull();
    expect(s.pump?.state).toBe("INHIBITED");
  });

  it("accepts a sensor fault that keeps the last valid level", () => {
    const s = parseStatus({ ...okStatus, latest_sensor_ok: false, valid_reading_age_sec: 20 });
    expect(s.level_cm).toBe(12.4);
    expect(s.latest_sensor_ok).toBe(false);
    expect(s.valid_reading_age_sec).toBe(20);
  });

  it("accepts a device that has never made contact", () => {
    const s = parseStatus({ ...okStatus, state: "NO_DATA", level_cm: null, last_valid_at: null, valid_reading_age_sec: null, online: false, last_seen_at: null });
    expect(s.last_seen_at).toBeNull();
    expect(s.online).toBe(false);
  });

  it.each([
    ["not an object", [] as unknown],
    ["missing online", { ...okStatus, online: undefined }],
    ["missing latest_sensor_ok", { ...okStatus, latest_sensor_ok: undefined }],
    ["unknown state", { ...okStatus, state: "FINE" }],
    ["level state without level", { ...okStatus, level_cm: null }],
    ["level without last_valid_at", { ...okStatus, last_valid_at: null }],
    ["negative level", { ...okStatus, level_cm: -3 }],
    ["string level", { ...okStatus, level_cm: "12" }],
    ["bad last_valid_at", { ...okStatus, last_valid_at: "yesterday" }],
    ["bad last_seen_at", { ...okStatus, last_seen_at: 5 }],
    ["negative age", { ...okStatus, valid_reading_age_sec: -1 }],
    ["missing thresholds", { ...okStatus, thresholds: undefined }],
    ["reversed thresholds", { ...okStatus, thresholds: { warning_cm: 20, critical_cm: 15 } }],
    ["physical pump mode", { ...okStatus, pump: { mode: "physical", state: "ON", reason: "x" } }],
    ["invalid pump state", { ...okStatus, pump: { mode: "simulated", state: "AUTO", reason: "x" } }]
  ])("rejects %s", (_name, payload) => {
    expect(() => parseStatus(payload)).toThrow();
  });
});

describe("parseMeasurements", () => {
  it("orders items by time, nulls invalid levels and derives state", () => {
    const rows = parseMeasurements({
      items: [
        { id: 3, level_cm: 21, valid: true, recorded_at: "2026-10-22T10:00:10Z" },
        { id: 1, level_cm: 12, valid: true, recorded_at: "2026-10-22T10:00:00Z" },
        { id: 2, valid: false, recorded_at: "2026-10-22T10:00:05Z" }
      ],
      count: 3
    }, 15, 20);
    expect(rows.map(r => r.id)).toEqual([1, 2, 3]);
    expect(rows[1].level).toBeNull();
    expect(rows[1].state).toBe("NO_DATA");
    expect(rows[1].sensorOk).toBe(false);
    expect(rows[0].state).toBe("NORMAL");
    expect(rows[2].state).toBe("CRITICAL");
  });

  it("rejects a valid item without a level", () => {
    expect(() => parseMeasurements({ items: [{ id: 1, valid: true, recorded_at: "2026-10-22T10:00:00Z" }] }, 15, 20)).toThrow();
  });

  it("rejects a response without items", () => {
    expect(() => parseMeasurements({}, 15, 20)).toThrow();
  });
});

describe("parseEvents", () => {
  it("maps event types and sorts newest first", () => {
    const rows = parseEvents({
      items: [
        { id: 1, type: "ONLINE", occurred_at: "2026-10-22T10:00:00Z" },
        { id: 2, type: "STATE_WARNING", occurred_at: "2026-10-22T10:01:00Z", level_cm: 15.5 },
        { id: 3, type: "OFFLINE", occurred_at: "2026-10-22T10:02:00Z" }
      ]
    });
    expect(rows.map(r => r.id)).toEqual([3, 2, 1]);
    expect(rows[0].online).toBe(false);
    expect(rows[2].online).toBe(true);
    expect(rows[1].severity).toBe("WARNING");
    expect(rows[1].description).toContain("15.5 cm");
  });

  it("never invents a level for connectivity events", () => {
    const [row] = parseEvents({ items: [{ id: 1, type: "OFFLINE", occurred_at: "2026-10-22T10:00:00Z" }] });
    expect(row.description).not.toMatch(/\d+ cm/);
  });

  it("keeps unknown types visible instead of dropping them", () => {
    const [row] = parseEvents({ items: [{ id: 1, type: "SOMETHING_NEW", occurred_at: "2026-10-22T10:00:00Z" }] });
    expect(row.type).toBe("System");
    expect(row.description).toContain("SOMETHING_NEW");
  });
});

describe("parseDevices", () => {
  it("parses /api/v1/devices items", () => {
    const list = parseDevices({ items: [{ id: "esp32-001", name: "Main Vessel" }, { id: "esp32-002", name: "Backup" }] });
    expect(list).toEqual([{ id: "esp32-001", name: "Main Vessel" }, { id: "esp32-002", name: "Backup" }]);
  });

  it("rejects malformed device lists", () => {
    expect(() => parseDevices({ items: [{ name: "No id" }] })).toThrow();
  });
});
