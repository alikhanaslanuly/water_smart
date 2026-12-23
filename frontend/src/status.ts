import type { Condition, StatusResponse } from "./types/telemetry";

export const OFFLINE_TIMEOUT_SEC = 15;

export interface Assessment {
  condition: Condition;
  isCurrent: boolean;
  validAgeSec: number | null;
}

export interface AssessInput {
  status: StatusResponse | null;
  fetchedAt: number | null;
  backendDown: boolean;
  nowMs: number;
}

export function assess({ status, fetchedAt, backendDown, nowMs }: AssessInput): Assessment {
  if (!status || fetchedAt === null) {
    return { condition: backendDown ? "backend_down" : "connecting", isCurrent: false, validAgeSec: null };
  }
  const elapsed = Math.max(0, Math.floor((nowMs - fetchedAt) / 1000));
  let validAgeSec: number | null = null;
  if (status.last_valid_at !== null) {
    validAgeSec = status.valid_reading_age_sec !== null
      ? status.valid_reading_age_sec + elapsed
      : Math.max(0, Math.floor((nowMs - Date.parse(status.last_valid_at)) / 1000));
  }
  const base = { isCurrent: false, validAgeSec };
  if (backendDown || elapsed > OFFLINE_TIMEOUT_SEC) return { ...base, condition: "backend_down" };
  if (!status.online) return { ...base, condition: "offline" };
  if (status.state === "NO_DATA" && (status.last_valid_at === null || status.level_cm === null)) {
    return { ...base, condition: "no_data" };
  }
  if (!status.latest_sensor_ok) return { ...base, condition: "sensor_fault" };
  if (status.state === "NO_DATA" || (validAgeSec !== null && validAgeSec > OFFLINE_TIMEOUT_SEC)) {
    return { ...base, condition: "stale" };
  }
  return { condition: "current", isCurrent: true, validAgeSec };
}
