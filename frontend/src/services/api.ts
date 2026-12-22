import type { DeviceItem, DrainEvent, DrainState, Measurement, PumpState, PumpStatus, Severity, StatusResponse } from "../types/telemetry";

const base = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
export const deviceId = import.meta.env.VITE_DEVICE_ID || "esp32-001";
export const apiConfigured = Boolean(base);
export const demoMode = import.meta.env.VITE_DEMO_MODE === "true";
export const isDemoEnabled = () => !apiConfigured && import.meta.env.VITE_DEMO_MODE === "true";

const REQUEST_TIMEOUT_MS = 4000;
export const HISTORY_LIMIT = 1000;
export const EVENTS_LIMIT = 200;

const isRecord = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);
const isFiniteNumber = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);
const isTimestamp = (v: unknown): v is string => typeof v === "string" && !Number.isNaN(Date.parse(v));

function parseState(value: unknown): DrainState {
  switch (value) {
    case "NORMAL":
    case "WARNING":
    case "CRITICAL":
    case "NO_DATA":
      return value;
    default:
      throw new Error("Status response has an unrecognised 'state'.");
  }
}

function parsePumpState(value: unknown): PumpState {
  switch (value) {
    case "ON":
    case "OFF":
    case "INHIBITED":
      return value;
    default:
      throw new Error("Status response has an invalid 'pump.state'.");
  }
}

function nullableTimestamp(raw: Record<string, unknown>, key: string): string | null {
  const v = raw[key];
  if (v === null || v === undefined) return null;
  if (!isTimestamp(v)) throw new Error(`Status response has an invalid '${key}' timestamp.`);
  return v;
}

export function parseStatus(raw: unknown): StatusResponse {
  if (!isRecord(raw)) throw new Error("Status response is not a JSON object.");
  if (typeof raw.online !== "boolean") throw new Error("Status response is missing a boolean 'online' field.");
  if (typeof raw.latest_sensor_ok !== "boolean") throw new Error("Status response is missing a boolean 'latest_sensor_ok' field.");

  const state = parseState(raw.state);
  const lastSeen = nullableTimestamp(raw, "last_seen_at");
  const lastValid = nullableTimestamp(raw, "last_valid_at");

  let level: number | null = null;
  if (raw.level_cm !== null && raw.level_cm !== undefined) {
    if (!isFiniteNumber(raw.level_cm) || raw.level_cm < 0) throw new Error("Status response has an invalid 'level_cm'.");
    level = raw.level_cm;
  }
  if (state !== "NO_DATA" && level === null) throw new Error("Status response reports a level state without 'level_cm'.");
  if (level !== null && lastValid === null) throw new Error("Status response has 'level_cm' but no 'last_valid_at'.");

  let age: number | null = null;
  if (raw.valid_reading_age_sec !== null && raw.valid_reading_age_sec !== undefined) {
    if (!isFiniteNumber(raw.valid_reading_age_sec) || raw.valid_reading_age_sec < 0) throw new Error("Status response has an invalid 'valid_reading_age_sec'.");
    age = Math.round(raw.valid_reading_age_sec);
  }

  const t = raw.thresholds;
  if (!isRecord(t) || !isFiniteNumber(t.warning_cm) || !isFiniteNumber(t.critical_cm) || !(t.warning_cm > 0) || !(t.critical_cm > t.warning_cm))
    throw new Error("Status response has invalid 'thresholds'.");

  const out: StatusResponse = {
    device_id: typeof raw.device_id === "string" ? raw.device_id : deviceId,
    state,
    level_cm: level,
    last_valid_at: lastValid,
    valid_reading_age_sec: age,
    latest_sensor_ok: raw.latest_sensor_ok,
    online: raw.online,
    last_seen_at: lastSeen,
    thresholds: { warning_cm: t.warning_cm, critical_cm: t.critical_cm }
  };

  if (raw.last_known_state !== undefined && raw.last_known_state !== null) {
    out.last_known_state = parseState(raw.last_known_state);
  }

  const tr = raw.trend;
  if (isRecord(tr)) {
    const rate = isFiniteNumber(tr.rate_cm_per_min) ? tr.rate_cm_per_min : 0;
    const eta = isFiniteNumber(tr.eta_to_critical_sec) ? tr.eta_to_critical_sec : null;
    const reason = typeof tr.unavailable_reason === "string" && tr.unavailable_reason.trim() !== "" ? tr.unavailable_reason : null;
    out.trend = { rate_cm_per_min: rate, eta_to_critical_sec: eta, unavailable_reason: reason };
  }

  if (raw.pump !== undefined && raw.pump !== null) {
    if (!isRecord(raw.pump)) throw new Error("Status response has an invalid 'pump' object.");
    if (raw.pump.mode !== "simulated") throw new Error("Status response 'pump.mode' must be 'simulated'.");
    const pState = parsePumpState(raw.pump.state);
    const pReason = typeof raw.pump.reason === "string" ? raw.pump.reason : "";
    const pump: PumpStatus = { mode: "simulated", state: pState, reason: pReason };
    out.pump = pump;
  }

  return out;
}

export function stateForLevel(level: number | null, warn: number, crit: number): DrainState {
  return level === null ? "NO_DATA" : level >= crit ? "CRITICAL" : level >= warn ? "WARNING" : "NORMAL";
}

export function parseMeasurements(raw: unknown, warn: number, crit: number): Measurement[] {
  if (!isRecord(raw) || !Array.isArray(raw.items)) throw new Error("History response has no 'items' array.");
  const out = raw.items.map((item, index): Measurement => {
    if (!isRecord(item)) throw new Error(`History item ${index} is not an object.`);
    if (!isFiniteNumber(item.id)) throw new Error(`History item ${index} has no numeric 'id'.`);
    if (!isTimestamp(item.recorded_at)) throw new Error(`History item ${index} has no valid 'recorded_at'.`);
    if (typeof item.valid !== "boolean") throw new Error(`History item ${index} has no boolean 'valid'.`);
    let level: number | null = null;
    if (item.valid) {
      if (!isFiniteNumber(item.level_cm) || item.level_cm < 0) throw new Error(`History item ${index} is valid but has no usable 'level_cm'.`);
      level = item.level_cm;
    }
    return {
      id: item.id,
      timestamp: item.recorded_at,
      level,
      state: stateForLevel(level, warn, crit),
      sensorOk: item.valid,
      seq: isFiniteNumber(item.seq) ? item.seq : null
    };
  });
  return out.sort((a, b) => Date.parse(a.timestamp) - Date.parse(b.timestamp) || a.id - b.id);
}

interface EventShape {
  severity: Severity;
  type: string;
  online?: boolean;
  description: (level: number | null) => string;
}

const EVENT_KINDS: Record<string, EventShape> = {
  STATE_NORMAL: { severity: "INFO", type: "Threshold", description: l => l === null ? "Water level returned to normal" : `Water level returned to normal (${l} cm)` },
  STATE_WARNING: { severity: "WARNING", type: "Threshold", description: l => l === null ? "Water level reached the warning threshold" : `Water level reached the warning threshold (${l} cm)` },
  STATE_CRITICAL: { severity: "CRITICAL", type: "Threshold", description: l => l === null ? "Water level exceeded the critical threshold" : `Water level exceeded the critical threshold (${l} cm)` },
  STATE_NO_DATA: { severity: "WARNING", type: "Data Quality", description: () => "State changed to NO DATA (no fresh valid reading)" },
  ONLINE: { severity: "INFO", type: "Connectivity", online: true, description: () => "Device came back online" },
  OFFLINE: { severity: "WARNING", type: "Connectivity", online: false, description: () => "Device went offline (no data within 15 s timeout)" },
  SENSOR_FAULT: { severity: "WARNING", type: "Device Health", description: () => "Sensor reported an invalid reading" },
  SENSOR_RECOVERED: { severity: "INFO", type: "Device Health", description: () => "Sensor readings are valid again" },
  PUMP_ON: { severity: "WARNING", type: "Pump (Simulated)", description: () => "Simulated pump switched ON" },
  PUMP_OFF: { severity: "INFO", type: "Pump (Simulated)", description: () => "Simulated pump switched OFF" },
  PUMP_INHIBITED: { severity: "WARNING", type: "Pump (Simulated)", description: () => "Simulated pump inhibited due to unsafe data state" }
};

export function parseEvents(raw: unknown, fallbackDevice = deviceId): DrainEvent[] {
  if (!isRecord(raw) || !Array.isArray(raw.items)) throw new Error("Events response has no 'items' array.");
  const out = raw.items.map((item, index): DrainEvent => {
    if (!isRecord(item)) throw new Error(`Event ${index} is not an object.`);
    if (!isFiniteNumber(item.id)) throw new Error(`Event ${index} has no numeric 'id'.`);
    const ts = isTimestamp(item.occurred_at) ? item.occurred_at : isTimestamp(item.created_at) ? item.created_at : null;
    if (!ts) throw new Error(`Event ${index} has no valid 'occurred_at'.`);
    if (typeof item.type !== "string") throw new Error(`Event ${index} has no 'type'.`);
    const level = isFiniteNumber(item.level_cm) ? item.level_cm : null;
    const kind = EVENT_KINDS[item.type];
    return {
      id: item.id,
      timestamp: ts,
      severity: kind?.severity ?? "INFO",
      type: kind?.type ?? "System",
      device: typeof item.device_id === "string" ? item.device_id : fallbackDevice,
      description: kind ? kind.description(level) : `Unrecognised event type: ${item.type}`,
      ...(kind?.online !== undefined ? { online: kind.online } : {})
    };
  });
  return out.sort((a, b) => Date.parse(b.timestamp) - Date.parse(a.timestamp) || b.id - a.id);
}

export function parseDevices(raw: unknown): DeviceItem[] {
  const list = Array.isArray(raw)
    ? raw
    : isRecord(raw) && Array.isArray(raw.items)
      ? raw.items
      : isRecord(raw) && Array.isArray(raw.devices)
        ? raw.devices
        : null;
  if (!list) throw new Error("Devices response has no items array.");
  return list.map((item, index): DeviceItem => {
    if (!isRecord(item) || typeof item.id !== "string" || item.id.trim() === "") {
      throw new Error(`Device ${index} has no valid 'id'.`);
    }
    return {
      id: item.id,
      name: typeof item.name === "string" && item.name.trim() !== "" ? item.name : item.id,
      ...(typeof item.location === "string" ? { location: item.location } : {})
    };
  });
}

async function getJson(path: string, label: string): Promise<unknown> {
  if (!base) throw new Error("API base URL is not configured.");
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const response = await fetch(`${base}${path}`, { headers: { Accept: "application/json" }, signal: controller.signal });
    if (!response.ok) throw new Error(`${label} endpoint returned HTTP ${response.status}.`);
    return await response.json();
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw new Error(`${label} request timed out.`);
    if (e instanceof SyntaxError) throw new Error(`${label} response is not valid JSON.`);
    if (e instanceof TypeError) throw new Error(`${label} request failed: server unreachable.`);
    throw e;
  } finally {
    clearTimeout(timer);
  }
}

const deviceQuery = (id: string) => `device_id=${encodeURIComponent(id)}`;

export async function fetchLiveStatus(activeDevice = deviceId): Promise<StatusResponse> {
  return parseStatus(await getJson(`/api/v1/status?${deviceQuery(activeDevice)}`, "Status"));
}

export async function fetchLiveMeasurements(warn: number, crit: number, activeDevice = deviceId): Promise<Measurement[]> {
  return parseMeasurements(await getJson(`/api/v1/measurements?${deviceQuery(activeDevice)}&limit=${HISTORY_LIMIT}`, "History"), warn, crit);
}

export async function fetchLiveEvents(activeDevice = deviceId): Promise<DrainEvent[]> {
  return parseEvents(await getJson(`/api/v1/events?${deviceQuery(activeDevice)}&limit=${EVENTS_LIMIT}`, "Events"), activeDevice);
}

export async function fetchLiveDevices(): Promise<DeviceItem[]> {
  return parseDevices(await getJson("/api/v1/devices", "Devices"));
}

export async function putThresholds(warning: number, critical: number, adminKey: string, activeDevice = deviceId): Promise<void> {
  if (!base) throw new Error("API base URL is not configured.");
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const response = await fetch(`${base}/api/v1/thresholds`, {
      method: "PUT",
      headers: { "Content-Type": "application/json", Accept: "application/json", "X-API-Key": adminKey },
      body: JSON.stringify({ device_id: activeDevice, warning_cm: warning, critical_cm: critical }),
      signal: controller.signal
    });
    if (response.status === 401) throw new Error("The server rejected the admin key.");
    if (response.status === 400) {
      let message = "The server rejected the thresholds.";
      try {
        const body: unknown = await response.json();
        if (isRecord(body) && isRecord(body.error) && typeof body.error.message === "string") message = body.error.message;
      } catch {
        message = "The server rejected the thresholds.";
      }
      throw new Error(message);
    }
    if (!response.ok) throw new Error(`Thresholds endpoint returned HTTP ${response.status}.`);
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw new Error("Threshold update timed out. Saved values are unchanged.");
    if (e instanceof TypeError) throw new Error("Threshold update failed: server unreachable. Saved values are unchanged.");
    throw e;
  } finally {
    clearTimeout(timer);
  }
}

export function toCsv(rows: Measurement[]): string {
  const escape = (value: unknown) => `"${String(value ?? "").replaceAll('"', '""')}"`;
  return [
    ["Timestamp", "Water Level (cm)", "State", "Sensor OK", "Sequence"].map(escape).join(","),
    ...rows.map(r => [r.timestamp, r.level, r.state, r.sensorOk, r.seq].map(escape).join(","))
  ].join("\r\n");
}
