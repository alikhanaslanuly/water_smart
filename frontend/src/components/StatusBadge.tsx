import { AlertTriangle } from "lucide-react";
import type { Condition, DrainState, Severity } from "../types/telemetry";
import { OFFLINE_TIMEOUT_SEC } from "../status";
import { fmtAge, fmtFull } from "../format";

export function Dot({ s }: { s: DrainState | Severity | "ok" | "bad" }) {
  const c = s === "NORMAL" ? "blue" : s === "WARNING" ? "orange" : s === "CRITICAL" || s === "bad" ? "red" : s === "ok" ? "green" : "gray";
  return <i className={`dot ${c}`} />;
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

const LEVEL_TEXT: Record<DrainState, [string, string]> = {
  NORMAL: ["NORMAL", "Water level is within the normal range."],
  WARNING: ["WARNING", "Water level is approaching the critical threshold."],
  CRITICAL: ["CRITICAL", "Water level has exceeded the critical threshold."],
  UNKNOWN: ["UNKNOWN", "Sensor reading is invalid or unavailable."]
};

export function Banner({ state, condition, level, lastValidTs, validAgeSec, apiNote }: BannerProps) {
  if (condition === "current") {
    const text = LEVEL_TEXT[state];
    return <div className={`banner ${state.toLowerCase()}`} role={state === "CRITICAL" ? "alert" : "status"}><AlertTriangle size={44} /><div><b>{text[0]}</b><p>{text[1]}</p></div></div>;
  }
  const head: Record<Exclude<Condition, "current">, [string, string]> = {
    connecting: ["CONNECTING", "Waiting for the first response from the server."],
    backend_down: ["SERVER DATA UNAVAILABLE", `The dashboard has no valid response from the server${apiNote ? ` (${apiNote.replace(/\.$/, "")})` : ""}. Values shown are the last received and are not current.`],
    offline: ["DEVICE OFFLINE", `No packet received within the ${OFFLINE_TIMEOUT_SEC} s timeout. Any level shown is historical, not current.`],
    no_data: ["NO DATA", "The server has no trustworthy measurement for this device."],
    sensor_fault: ["SENSOR FAULT", "The device is online but its latest reading is invalid. Any level shown is the last valid one, not current."],
    stale: ["NO DATA", `The last valid reading is older than ${OFFLINE_TIMEOUT_SEC} s. Any level shown is not current.`]
  };
  const [title, body] = head[condition];
  return (
    <div className="banner unknown" role="status">
      <AlertTriangle size={44} />
      <div>
        <b>{title}</b>
        <p>{body}</p>
        {lastValidTs !== null && level !== null && <p className="banner-last">Last valid reading: {level} cm at {fmtFull(lastValidTs)} ({fmtAge(validAgeSec)} ago)</p>}
        {lastValidTs === null && condition !== "connecting" && <p className="banner-last">No valid reading has been received yet.</p>}
      </div>
    </div>
  );
}
