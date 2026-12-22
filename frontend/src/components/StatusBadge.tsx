import { AlertOctagon, AlertTriangle, CheckCircle2, Clock3, Radio, ServerOff, WifiOff } from "lucide-react";
import type { Condition, DrainState, Severity } from "../types/telemetry";
import { OFFLINE_TIMEOUT_SEC } from "../status";
import { fmtAge, fmtFull } from "../format";

export function Dot({ s, pulse = false }: { s: DrainState | Severity | "ok" | "bad"; pulse?: boolean }) {
  const c =
    s === "NORMAL"
      ? "blue"
      : s === "WARNING"
        ? "orange"
        : s === "CRITICAL" || s === "bad"
          ? "red"
          : s === "ok"
            ? "green"
            : "gray";
  return <i className={`dot ${c}${pulse && c === "green" ? " pulse" : ""}`} aria-hidden="true" />;
}

export function StatusBadge({ kind, children }: { kind: string; children: React.ReactNode }) {
  return <span className={`pill ${kind}`}>{children}</span>;
}

interface BannerProps {
  state: DrainState;
  condition: Condition;
  level: number | null;
  lastValidTs: string | null;
  validAgeSec: number | null;
  apiNote: string | null;
}

const LEVEL_TEXT: Record<DrainState, [string, string, string]> = {
  NORMAL: ["LIVE TELEMETRY", "NORMAL", "Water level is within the normal range."],
  WARNING: ["THRESHOLD ADVISORY", "WARNING", "Water level is approaching the critical threshold."],
  CRITICAL: ["ACTION REQUIRED", "CRITICAL", "Water level has exceeded the critical threshold."],
  NO_DATA: ["TELEMETRY ADVISORY", "NO DATA", "No trustworthy current water-level reading is available."]
};

export function Banner({ state, condition, level, lastValidTs, validAgeSec, apiNote }: BannerProps) {
  if (condition === "current") {
    const [tag, title, body] = LEVEL_TEXT[state];
    const Icon = state === "NORMAL" ? CheckCircle2 : state === "CRITICAL" ? AlertOctagon : AlertTriangle;
    const cls = state === "NO_DATA" ? "unknown" : state.toLowerCase();
    return (
      <div className={`banner ${cls}`} role={state === "CRITICAL" ? "alert" : "status"}>
        <span className="banner-ico" aria-hidden="true">
          <Icon size={22} />
        </span>
        <div className="banner-body">
          <div className="banner-head-row">
            <b>{title}</b>
            <span className="banner-tag">{tag}</span>
          </div>
          <p>{body}</p>
        </div>
      </div>
    );
  }
  const head: Record<Exclude<Condition, "current">, [string, string, typeof AlertTriangle]> = {
    connecting: ["CONNECTING", "Waiting for the first response from the server.", Radio],
    backend_down: [
      "SERVER DATA UNAVAILABLE",
      `The dashboard has no valid response from the server${apiNote ? ` (${apiNote.replace(/\.$/, "")})` : ""}. Values shown are the last received and are not current.`,
      ServerOff
    ],
    offline: [
      "DEVICE OFFLINE",
      `No packet received within the ${OFFLINE_TIMEOUT_SEC} s timeout. Any level shown is historical, not current.`,
      WifiOff
    ],
    no_data: ["NO DATA", "The server has no trustworthy measurement for this device.", AlertOctagon],
    sensor_fault: [
      "SENSOR FAULT",
      "The device is online but its latest reading is invalid. Any level shown is the last valid one, not current.",
      AlertTriangle
    ],
    stale: [
      "NO DATA",
      `The last valid reading is older than ${OFFLINE_TIMEOUT_SEC} s. Any level shown is not current.`,
      Clock3
    ]
  };
  const [title, body, Icon] = head[condition];
  return (
    <div className="banner unknown" role="status">
      <span className="banner-ico" aria-hidden="true">
        <Icon size={22} />
      </span>
      <div className="banner-body">
        <div className="banner-head-row">
          <b>{title}</b>
          <span className="banner-tag">FRESHNESS NOTICE</span>
        </div>
        <p>{body}</p>
        {lastValidTs !== null && level !== null && (
          <p className="banner-last">
            Last valid reading: {level} cm at {fmtFull(lastValidTs)} ({fmtAge(validAgeSec)} ago)
          </p>
        )}
        {lastValidTs === null && condition !== "connecting" && (
          <p className="banner-last">No valid reading has been received yet.</p>
        )}
      </div>
    </div>
  );
}
