import http from "node:http";

const PORT = Number(process.env.PORT || 8080);
const ADMIN_KEY = process.env.ADMIN_API_KEY || "change-me-admin-key";
const DEFAULT_DEVICE = process.env.DEVICE_ID || "esp32-001";
const OFFLINE_TIMEOUT_SEC = 15;
const SCENARIOS = ["normal", "rising", "critical", "sensor_fault", "offline", "no_data", "server_error", "malformed"];

const DEVICES = [
  { id: DEFAULT_DEVICE, name: "Main Vessel Sensor", location: "Laboratory Test Vessel - Site A" },
  { id: "esp32-002", name: "Backup Channel Sensor", location: "Laboratory Test Vessel - Site B" }
];

let scenario = process.env.SCENARIO || "normal";
let thresholds = { warning_cm: 15, critical_cm: 20 };
let scenarioStart = Date.now();
let lastPumpState = "OFF";
const start = Date.now();

const iso = ms => new Date(ms).toISOString();

const levelAt = (ms, devId) => {
  const offset = devId === "esp32-002" ? -1.5 : 0;
  const t = (ms - start) / 1000;
  if (scenario === "critical") return Math.round((thresholds.critical_cm + 1.4 + offset) * 10) / 10;
  if (scenario === "rising") return Math.round(Math.min(24.5, Math.max(0, 8 + ((ms - scenarioStart) / 1000) * 0.15 + offset)) * 10) / 10;
  return Math.round(Math.max(0, 11 + Math.sin(t / 20) * 1.8 + offset) * 10) / 10;
};

const stateFor = level => (level === null ? "NO_DATA" : level >= thresholds.critical_cm ? "CRITICAL" : level >= thresholds.warning_cm ? "WARNING" : "NORMAL");

function pumpFor(state, online, sensorOk) {
  if (!online) return { mode: "simulated", state: "INHIBITED", reason: "Device offline for more than 15 s" };
  if (!sensorOk || state === "NO_DATA") return { mode: "simulated", state: "INHIBITED", reason: "No valid current sensor reading" };
  if (state === "CRITICAL") {
    lastPumpState = "ON";
    return { mode: "simulated", state: "ON", reason: "Critical water level reached (simulated)" };
  }
  if (state === "NORMAL") {
    lastPumpState = "OFF";
    return { mode: "simulated", state: "OFF", reason: "Water level is within normal range" };
  }
  return { mode: "simulated", state: lastPumpState, reason: `Warning zone: holding previous state (${lastPumpState})` };
}

function statusBody(devId) {
  const now = Date.now();
  const sinceScenario = Math.floor((now - scenarioStart) / 1000);
  if (scenario === "no_data") {
    return {
      device_id: devId,
      state: "NO_DATA",
      last_known_state: "NORMAL",
      level_cm: null,
      last_valid_at: null,
      valid_reading_age_sec: null,
      latest_sensor_ok: false,
      online: true,
      last_seen_at: iso(now),
      thresholds,
      trend: { rate_cm_per_min: 0, eta_to_critical_sec: null, unavailable_reason: "No valid measurements available" },
      pump: pumpFor("NO_DATA", true, false)
    };
  }
  if (scenario === "offline") {
    const lastContact = scenarioStart;
    const level = levelAt(lastContact, devId);
    const age = Math.floor((now - lastContact) / 1000);
    const online = sinceScenario < OFFLINE_TIMEOUT_SEC;
    const st = age > OFFLINE_TIMEOUT_SEC ? "NO_DATA" : stateFor(level);
    return {
      device_id: devId,
      state: st,
      last_known_state: stateFor(level),
      level_cm: level,
      last_valid_at: iso(lastContact),
      valid_reading_age_sec: age,
      latest_sensor_ok: true,
      online,
      last_seen_at: iso(lastContact),
      thresholds,
      trend: { rate_cm_per_min: 0, eta_to_critical_sec: null, unavailable_reason: "Device is offline" },
      pump: pumpFor(st, online, true)
    };
  }
  if (scenario === "sensor_fault") {
    const lastValid = scenarioStart;
    const level = levelAt(lastValid, devId);
    const age = Math.floor((now - lastValid) / 1000);
    const st = age > OFFLINE_TIMEOUT_SEC ? "NO_DATA" : stateFor(level);
    return {
      device_id: devId,
      state: st,
      last_known_state: stateFor(level),
      level_cm: level,
      last_valid_at: iso(lastValid),
      valid_reading_age_sec: age,
      latest_sensor_ok: false,
      online: true,
      last_seen_at: iso(now),
      thresholds,
      trend: { rate_cm_per_min: 0, eta_to_critical_sec: null, unavailable_reason: "Latest sensor reading is invalid" },
      pump: pumpFor(st, true, false)
    };
  }
  const level = levelAt(now, devId);
  const st = stateFor(level);
  const rate = scenario === "rising" ? 9 : 0;
  const eta = scenario === "rising" && level < thresholds.critical_cm ? Math.round(((thresholds.critical_cm - level) / rate) * 60) : null;
  const reason = eta !== null ? null : level >= thresholds.critical_cm ? "Level is already at or above critical threshold" : "Water level is not rising steadily";
  return {
    device_id: devId,
    state: st,
    last_known_state: st,
    level_cm: level,
    last_valid_at: iso(now),
    valid_reading_age_sec: 0,
    latest_sensor_ok: true,
    online: true,
    last_seen_at: iso(now),
    thresholds,
    trend: { rate_cm_per_min: rate, eta_to_critical_sec: eta, unavailable_reason: reason },
    pump: pumpFor(st, true, true)
  };
}

function historyBody(limit, devId) {
  const now = Date.now();
  const items = [];
  const count = Math.min(limit, 360);
  for (let i = count - 1; i >= 0; i--) {
    if (i >= 45 && i <= 48) continue;
    const at = now - i * 5000;
    const invalid = i % 97 === 5;
    items.push(
      invalid
        ? { id: count - i, valid: false, recorded_at: iso(at), seq: 1000 + (count - i) }
        : { id: count - i, level_cm: levelAt(at, devId), valid: true, recorded_at: iso(at), seq: 1000 + (count - i) }
    );
  }
  return { items, count: items.length };
}

function eventsBody(devId) {
  const now = Date.now();
  const items = [
    { id: 5, type: "PUMP_OFF", occurred_at: iso(now - 300000), device_id: devId },
    { id: 4, type: "STATE_WARNING", occurred_at: iso(now - 600000), level_cm: 15.3, device_id: devId },
    { id: 3, type: "ONLINE", occurred_at: iso(now - 1500000), device_id: devId },
    { id: 2, type: "OFFLINE", occurred_at: iso(now - 1560000), device_id: devId },
    { id: 1, type: "STATE_NORMAL", occurred_at: iso(now - 3600000), level_cm: 11.9, device_id: devId }
  ];
  return { items, count: items.length };
}

const send = (res, code, body) => {
  res.writeHead(code, {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type, X-API-Key, Accept",
    "Access-Control-Allow-Methods": "GET, PUT, POST, OPTIONS"
  });
  res.end(typeof body === "string" ? body : JSON.stringify(body));
};

const readBody = req => new Promise(resolve => { let data = ""; req.on("data", c => { data += c; }); req.on("end", () => resolve(data)); });

http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);
  const devId = url.searchParams.get("device_id") || DEFAULT_DEVICE;
  if (req.method === "OPTIONS") return send(res, 204, "");
  if (url.pathname.startsWith("/__scenario/")) {
    const name = url.pathname.split("/").pop();
    if (!SCENARIOS.includes(name)) return send(res, 400, { error: { code: "validation_error", message: `scenario must be one of ${SCENARIOS.join(", ")}` } });
    scenario = name;
    scenarioStart = Date.now();
    return send(res, 200, { scenario });
  }
  if (scenario === "server_error" && url.pathname.startsWith("/api/v1/")) return send(res, 500, { error: { code: "internal", message: "simulated failure" } });
  if (scenario === "malformed" && url.pathname === "/api/v1/status") return send(res, 200, { online: "yes" });
  if (url.pathname === "/health") return send(res, 200, { ok: true, server_time: iso(Date.now()) });
  if (url.pathname === "/api/v1/devices" && req.method === "GET") return send(res, 200, { items: DEVICES });
  if (url.pathname === "/api/v1/status" && req.method === "GET") return send(res, 200, statusBody(devId));
  if (url.pathname === "/api/v1/measurements" && req.method === "GET") return send(res, 200, historyBody(Number(url.searchParams.get("limit")) || 100, devId));
  if (url.pathname === "/api/v1/events" && req.method === "GET") return send(res, 200, eventsBody(devId));
  if (url.pathname === "/api/v1/thresholds" && req.method === "GET") return send(res, 200, { device_id: devId, ...thresholds });
  if (url.pathname === "/api/v1/thresholds" && req.method === "PUT") {
    if (req.headers["x-api-key"] !== ADMIN_KEY) return send(res, 401, { error: { code: "unauthorized", message: "invalid key" } });
    let body;
    try { body = JSON.parse(await readBody(req)); } catch { return send(res, 400, { error: { code: "validation_error", message: "body is not valid JSON" } }); }
    const { warning_cm: w, critical_cm: k } = body ?? {};
    if (!Number.isFinite(w) || !Number.isFinite(k) || w <= 0 || k <= w) return send(res, 400, { error: { code: "validation_error", message: "critical_cm must be greater than warning_cm" } });
    thresholds = { warning_cm: w, critical_cm: k };
    return send(res, 200, { device_id: body.device_id || devId, ...thresholds });
  }
  return send(res, 404, { error: { code: "not_found", message: "unknown route" } });
}).listen(PORT, () => console.log(`mock API on http://localhost:${PORT} scenario=${scenario}`));
