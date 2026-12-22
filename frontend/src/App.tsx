import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, Bell, Cpu, Droplet, History, Home, Settings } from "lucide-react";
import { apiConfigured, putThresholds } from "./services/api";
import { useLiveData } from "./useLiveData";
import { assess, OFFLINE_TIMEOUT_SEC } from "./status";
import type { Assessment } from "./status";
import type { ConfigChange, ConnEvent, Ctx, DrainEvent, DrainState, Measurement, Page, Thresholds } from "./types/telemetry";
import { CRIT_DEFAULT, WARN_DEFAULT, makeConnEvents, makeEvents, makeMeasurements, stateFor } from "./data";
import { fmtFull, r1 } from "./format";
import Dashboard from "./pages/Dashboard";
import HistoryPage from "./pages/History";
import EventsPage from "./pages/Events";
import DevicePage from "./pages/DeviceStatus";
import SettingsPage from "./pages/ThresholdSettings";
import BaselineDashboard from "./pages/BaselineDashboard";

const NAV: { label: Page; icon: typeof Home }[] = [
  { label: "Dashboard", icon: Home },
  { label: "History", icon: History },
  { label: "Events", icon: AlertTriangle },
  { label: "Device Status", icon: Cpu },
  { label: "Threshold Settings", icon: Settings }
];
const DEFAULTS: Thresholds = { warning: WARN_DEFAULT, critical: CRIT_DEFAULT, offlineTimeout: 15, trendEnabled: true };

function loadThresholds(): Thresholds {
  try {
    const raw = JSON.parse(localStorage.getItem("drainage-thresholds") ?? "null");
    const num = (v: unknown) => (typeof v === "number" && Number.isFinite(v) && v > 0 ? v : null);
    const warning = num(raw?.warning), critical = num(raw?.critical), offlineTimeout = num(raw?.offlineTimeout);
    if (warning === null || critical === null || critical <= warning) return DEFAULTS;
    return { warning, critical, offlineTimeout: offlineTimeout ?? DEFAULTS.offlineTimeout, trendEnabled: typeof raw?.trendEnabled === "boolean" ? raw.trendEnabled : DEFAULTS.trendEnabled };
  } catch { return DEFAULTS; }
}

const baselineVariant = new URLSearchParams(window.location.search).get("variant") === "baseline";

const lastValid = (list: Measurement[]) => {
  for (let i = list.length - 1; i >= 0; i--) if (list[i].sensorOk && list[i].level !== null) return list[i];
  return null;
};

export default function App() {
  const [page, setPage] = useState<Page>("Dashboard");
  const [now, setNow] = useState(new Date());
  const [seed] = useState(() => Date.now());
  const [demoMeasurements, setDemoMeasurements] = useState<Measurement[]>(() => (apiConfigured ? [] : makeMeasurements(seed)));
  const [demoEvents] = useState<DrainEvent[]>(() => (apiConfigured ? [] : makeEvents(seed)));
  const [demoConnEvents] = useState<ConnEvent[]>(() => (apiConfigured ? [] : makeConnEvents(seed)));
  const [savedDemo, setSavedDemo] = useState<Thresholds>(loadThresholds);
  const [changes, setChanges] = useState<ConfigChange[]>(() => apiConfigured ? [] : [
    { id: 1, timestamp: new Date(seed - 2 * 60000).toISOString(), parameter: "Warning Threshold", oldValue: "55 cm", newValue: "60 cm", by: "User" },
    { id: 2, timestamp: new Date(seed - 2 * 60000).toISOString(), parameter: "Critical Threshold", oldValue: "70 cm", newValue: "75 cm", by: "User" },
    { id: 3, timestamp: new Date(seed - 2 * 86400000).toISOString(), parameter: "Offline Timeout", oldValue: "10 s", newValue: "15 s", by: "User" },
    { id: 4, timestamp: new Date(seed - 7 * 86400000).toISOString(), parameter: "Trend Estimation", oldValue: "Disabled", newValue: "Enabled", by: "User" }
  ]);
  const [lastRefresh, setLastRefresh] = useState(new Date(seed - 12000));
  const live = useLiveData(apiConfigured);

  useEffect(() => { const t = setInterval(() => setNow(new Date()), 1000); return () => clearInterval(t); }, []);

  const refresh = () => {
    if (apiConfigured) { live.refresh(); return; }
    setLastRefresh(new Date());
    setDemoMeasurements(makeMeasurements(Date.now()));
  };

  const saveLiveThresholds = async (warning: number, critical: number, adminKey: string) => {
    await putThresholds(warning, critical, adminKey);
    await live.refresh();
  };

  const measurements = apiConfigured ? live.measurements : demoMeasurements;
  const events = apiConfigured ? live.events : demoEvents;
  const connEvents: ConnEvent[] = apiConfigured
    ? live.events.filter(e => e.online !== undefined).map(e => ({ id: e.id, timestamp: e.timestamp, online: e.online as boolean, details: e.description }))
    : demoConnEvents;

  const status = live.status;
  const demoLatest = demoMeasurements[demoMeasurements.length - 1];
  const demoValid = lastValid(demoMeasurements);

  const assessment: Assessment = apiConfigured
    ? assess({ status, fetchedAt: live.fetchedAt, backendDown: live.statusError !== null, nowMs: now.getTime() })
    : { condition: "current", isCurrent: true, validAgeSec: demoValid ? Math.max(0, Math.round((now.getTime() - new Date(demoValid.timestamp).getTime()) / 1000)) : null };
  const { condition, isCurrent, validAgeSec } = assessment;
  const contactKnown = apiConfigured ? condition !== "connecting" && condition !== "backend_down" : true;

  const thresholdsKnown = apiConfigured ? status !== null : true;
  const saved: Thresholds = apiConfigured
    ? { warning: status?.thresholds.warning_cm ?? 15, critical: status?.thresholds.critical_cm ?? 20, offlineTimeout: OFFLINE_TIMEOUT_SEC, trendEnabled: true }
    : savedDemo;
  const warn = saved.warning;
  const crit = saved.critical;

  const level = apiConfigured ? status?.level_cm ?? null : demoLatest.level;
  const state: DrainState = apiConfigured ? status?.state ?? "UNKNOWN" : (stateFor(level, warn, crit) as DrainState);
  const online = apiConfigured ? (contactKnown && status ? status.online : null) : true;
  const sensorOk = apiConfigured ? (contactKnown && status ? status.latest_sensor_ok : null) : true;
  const lastValidTs = apiConfigured ? status?.last_valid_at ?? null : demoValid?.timestamp ?? null;
  const lastSeenTs = apiConfigured ? status?.last_seen_at ?? null : demoLatest.timestamp;
  const lastTs = lastSeenTs ?? (measurements.length ? measurements[measurements.length - 1].timestamp : new Date(seed).toISOString());

  const validList = measurements.filter(m => m.sensorOk && m.level !== null);
  const delta = isCurrent && level !== null && validList.length >= 2
    ? r1((validList[validList.length - 1].level as number) - (validList[validList.length - 2].level as number))
    : null;

  const eta = useMemo(() => {
    if (apiConfigured) {
      const t = status?.trend?.eta_to_critical_sec;
      return isCurrent && t ? Math.round(t / 60) : null;
    }
    if (!savedDemo.trendEnabled || level === null || level >= crit) return null;
    const pts = demoMeasurements.filter(m => m.sensorOk && m.level !== null).slice(-6);
    if (pts.length < 5) return null;
    const xs = pts.map((_, i) => i * 5), ys = pts.map(p => p.level as number);
    const mx = xs.reduce((a, b) => a + b) / xs.length, my = ys.reduce((a, b) => a + b) / ys.length;
    const slope = xs.reduce((a, x, i) => a + (x - mx) * (ys[i] - my), 0) / xs.reduce((a, x) => a + (x - mx) ** 2, 0);
    return slope > 0.05 ? Math.round((crit - level) / slope) : null;
  }, [demoMeasurements, savedDemo.trendEnabled, level, crit, status, isCurrent]);

  const headerRefresh = apiConfigured ? (live.fetchedAt ? new Date(live.fetchedAt) : null) : lastRefresh;
  const modeLabel = !apiConfigured ? "Demo / Mock Data" : condition === "backend_down" ? "Live — no server data" : "Live";

  const ctx: Ctx = {
    level, warn, crit, state, condition, isCurrent, online, sensorOk, lastTs, lastValidTs, lastSeenTs, validAgeSec, delta, eta,
    measurements, events, connEvents, now, saved, setSaved: setSavedDemo, changes, setChanges, refresh,
    isLive: apiConfigured, thresholdsKnown, setPage, apiNote: live.statusError, historyNote: live.historyError, eventsNote: live.eventsError,
    saveLiveThresholds
  };

  if (baselineVariant) {
    return (
      <div className="app">
        <header className="top"><div className="brand"><Droplet size={34} fill="#1f8bff" color="#1f8bff" /><span>Smart Drainage System</span></div></header>
        <main className="main solo" id="main" tabIndex={-1}><BaselineDashboard {...ctx} /></main>
      </div>
    );
  }

  return (
    <div className="app">
      <a className="skip" href="#main">Skip to main content</a>
      <header className="top">
        <div className="brand"><Droplet size={34} fill="#1f8bff" color="#1f8bff" /><span>Smart Drainage System</span></div>
        <span className={`mode ${apiConfigured && condition !== "backend_down" ? "live" : ""}`}>{modeLabel}</span>
        <div className="top-r">
          <span className="onl"><i className={`dot ${online === null ? "gray" : online ? "green" : "red"}`} />{online === null ? "Unknown" : online ? "Online" : "Offline"}</span>
          <span className="sep" />
          <span className="upd">Last updated: {headerRefresh ? fmtFull(headerRefresh) : "—"}</span>
          <span className="sep" />
          <button className="icon-btn" aria-label="Notifications"><Bell size={20} /></button>
          <span className="avatar">U</span>
        </div>
      </header>
      <aside className="side">
        <nav aria-label="Main">
          {NAV.map(({ label, icon: Icon }) => (
            <button key={label} className={page === label ? "nav active" : "nav"} onClick={() => setPage(label)} aria-current={page === label ? "page" : undefined}>
              <Icon size={20} fill={page === label && (label === "Dashboard" || label === "Events") ? "currentColor" : "none"} strokeWidth={page === label ? 2.4 : 2} />{label}
            </button>
          ))}
        </nav>
      </aside>
      <main className="main" id="main" tabIndex={-1}>
        {page === "Dashboard" && <Dashboard {...ctx} />}
        {page === "History" && <HistoryPage {...ctx} />}
        {page === "Events" && <EventsPage {...ctx} />}
        {page === "Device Status" && <DevicePage {...ctx} />}
        {page === "Threshold Settings" && <SettingsPage key={String(thresholdsKnown)} {...ctx} />}
      </main>
    </div>
  );
}
