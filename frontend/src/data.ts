import type { ConnEvent, DrainEvent, Measurement } from "./types/telemetry";

export const WARN_DEFAULT = 15;
export const CRIT_DEFAULT = 20;
export const TANK_MAX_CM = 25;

function rng(seed: number) {
  return () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
}

export const stateFor = (level: number | null, warn: number, crit: number) =>
  level === null ? "UNKNOWN" : level >= crit ? "CRITICAL" : level >= warn ? "WARNING" : "NORMAL";

export function makeMeasurements(now = Date.now()): Measurement[] {
  const r = rng(7);
  const n = 73;
  let level = 6.2;
  const out: Measurement[] = [];
  const gapIndices = new Set([20, 21, 22]);
  const invalidIndices = new Set([34, 54]);
  const tail = [13.4, 14.1, 14.8, 15.6, 16.4];

  for (let i = 0; i < n; i++) {
    const t = i / (n - 1);
    const target = 6.2 + 7.2 * Math.pow(t, 1.08) + Math.sin(t * 8) * 0.85 * (1 - t * 0.5);
    level += (target - level) * 0.55 + (r() - 0.5) * 0.35;
    if (gapIndices.has(i)) continue;
    const sensorOk = !invalidIndices.has(i);
    const computed = i >= n - 5 ? tail[i - (n - 5)] : Math.min(TANK_MAX_CM, Math.max(0, Math.round(level * 10) / 10));
    const lv = sensorOk ? computed : null;
    out.push({
      id: out.length + 1,
      timestamp: new Date(now - 10000 - (n - 1 - i) * 5 * 60000).toISOString(),
      level: lv,
      state: stateFor(lv, WARN_DEFAULT, CRIT_DEFAULT),
      sensorOk,
      seq: 951 + i
    });
  }
  return out;
}

const ago = (min: number, now: number) => new Date(now - min * 60000).toISOString();

export function makeEvents(now = Date.now()): DrainEvent[] {
  const base: [number, DrainEvent["severity"], string, string, string][] = [
    [4, "WARNING", "Threshold", "esp32-001", "Water level reached warning threshold (15.6 cm)"],
    [19, "INFO", "Threshold", "esp32-001", "Water level returned to normal (13.2 cm)"],
    [36, "CRITICAL", "Threshold", "esp32-001", "Water level exceeded critical threshold (20.4 cm)"],
    [51, "INFO", "Connectivity", "esp32-001", "Device came back online"],
    [66, "WARNING", "Threshold", "esp32-001", "Water level reached warning threshold (15.2 cm)"],
    [80, "INFO", "Data Quality", "esp32-001", "Invalid sensor reading excluded from state"],
    [104, "CRITICAL", "Device Health", "esp32-001", "Sensor health check failed"],
    [131, "WARNING", "Connectivity", "esp32-001", "Device went offline (15 s timeout)"],
    [166, "WARNING", "Threshold", "esp32-001", "Water level approached warning threshold (15.0 cm)"],
    [214, "INFO", "System", "System", "Demo session initialized"],
    [250, "INFO", "Threshold", "esp32-001", "Water level returned to normal (11.8 cm)"],
    [281, "WARNING", "Threshold", "esp32-001", "Water level reached warning threshold (15.9 cm)"],
    [318, "INFO", "Connectivity", "esp32-001", "Device came back online"],
    [362, "WARNING", "Connectivity", "esp32-001", "Device went offline (15 s timeout)"],
    [401, "CRITICAL", "Threshold", "esp32-001", "Water level exceeded critical threshold (21.1 cm)"]
  ];
  return base.map(([m, severity, type, device, description], i) => ({
    id: i + 1,
    timestamp: ago(m, now),
    severity,
    type,
    device,
    description
  }));
}

export const makeConnEvents = (now = Date.now()): ConnEvent[] => [
  { id: 1, timestamp: ago(51, now), online: true, details: "Device came back online" },
  { id: 2, timestamp: ago(131, now), online: false, details: "No packet received within 15 s timeout" },
  { id: 3, timestamp: ago(318, now), online: true, details: "Device came back online" },
  { id: 4, timestamp: ago(362, now), online: false, details: "No packet received within 15 s timeout" }
];
