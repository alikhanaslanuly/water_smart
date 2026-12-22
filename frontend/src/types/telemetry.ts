import type { Dispatch, SetStateAction } from "react";
import type { Theme } from "../theme";

export type Page = "Dashboard" | "History" | "Events" | "Device Status" | "Threshold Settings";
export type DrainState = "NORMAL" | "WARNING" | "CRITICAL" | "UNKNOWN";
export type Severity = "INFO" | "WARNING" | "CRITICAL";
export type Condition = "connecting" | "backend_down" | "offline" | "no_data" | "sensor_fault" | "stale" | "current";
export interface ConfigChange { id: number; timestamp: string; parameter: string; oldValue: string; newValue: string; by: string }

export interface Measurement {
  id: number;
  timestamp: string;
  level: number | null;
  state: DrainState;
  sensorOk: boolean;
  seq: number | null;
}
export interface DrainEvent {
  id: number;
  timestamp: string;
  severity: Severity;
  type: string;
  device: string;
  description: string;
  online?: boolean;
}
export interface Thresholds {
  warning: number;
  critical: number;
  offlineTimeout: number;
  trendEnabled: boolean;
}
export interface StatusResponse {
  device_id: string;
  state: DrainState;
  level_cm: number | null;
  last_valid_at: string | null;
  valid_reading_age_sec: number | null;
  latest_sensor_ok: boolean;
  online: boolean;
  last_seen_at: string | null;
  thresholds: { warning_cm: number; critical_cm: number };
  trend?: { rate_cm_per_min: number; eta_to_critical_sec: number | null };
}

export interface ConnEvent { id: number; timestamp: string; online: boolean; details: string }

export interface Ctx {
  level: number | null;
  warn: number;
  crit: number;
  state: DrainState;
  condition: Condition;
  isCurrent: boolean;
  online: boolean | null;
  sensorOk: boolean | null;
  lastTs: string;
  lastValidTs: string | null;
  lastSeenTs: string | null;
  validAgeSec: number | null;
  delta: number | null;
  eta: number | null;
  measurements: Measurement[];
  events: DrainEvent[];
  connEvents: ConnEvent[];
  now: Date;
  saved: Thresholds;
  setSaved: Dispatch<SetStateAction<Thresholds>>;
  changes: ConfigChange[];
  setChanges: Dispatch<SetStateAction<ConfigChange[]>>;
  refresh: () => void;
  isLive: boolean;
  thresholdsKnown: boolean;
  setPage: (page: Page) => void;
  apiNote: string | null;
  historyNote: string | null;
  eventsNote: string | null;
  saveLiveThresholds: (warning: number, critical: number, adminKey: string) => Promise<void>;
  theme: Theme;
}
