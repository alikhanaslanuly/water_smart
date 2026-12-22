import { useEffect, useState } from "react";
import { AlertTriangle, Bell, Cpu, History, Home, Moon, Settings, Sun } from "lucide-react";
import { apiConfigured, deviceId as defaultDeviceId, isDemoEnabled, putThresholds } from "./services/api";
import { useLiveData } from "./useLiveData";
import { useTheme } from "./theme";
import { assess, OFFLINE_TIMEOUT_SEC } from "./status";
import type { Assessment } from "./status";
import type { ConfigChange, ConnEvent, Ctx, DeviceItem, DrainEvent, DrainState, Measurement, Page, PumpStatus, Thresholds } from "./types/telemetry";
import { CRIT_DEFAULT, WARN_DEFAULT, makeConnEvents, makeEvents, makeMeasurements, stateFor } from "./data";
import { r1 } from "./format";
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
const DEFAULTS: Thresholds = { warning: WARN_DEFAULT, critical: CRIT_DEFAULT, offlineTimeout: 15, trendEnabled: false };

function BrandEmblem() {
  return (
    <span className="brand-mark" aria-hidden="true">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
        <path d="M4 15.5C6.2 13.8 8.3 13.8 10.5 15.5C12.7 17.2 14.8 17.2 17 15.5C18.2 14.6 19.2 14.3 20 14.3" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
        <path d="M4 19.5C6.2 17.8 8.3 17.8 10.5 19.5C12.7 21.2 14.8 21.2 17 19.5C18.2 18.6 19.2 18.3 20 18.3" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeOpacity="0.65" />
        <path d="M12 4V11.5M8.5 7.5H15.5" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
      </svg>
    </span>
  );
}

function loadThresholds(): Thresholds {
  try {
    const raw = JSON.parse(localStorage.getItem("drainage-thresholds") ?? "null");
    const num = (v: unknown) => (typeof v === "number" && Number.isFinite(v) && v > 0 ? v : null);
    const warning = num(raw?.warning), critical = num(raw?.critical), offlineTimeout = num(raw?.offlineTimeout);
    if (warning === null || critical === null || critical <= warning) return DEFAULTS;
    return { warning, critical, offlineTimeout: offlineTimeout ?? DEFAULTS.offlineTimeout, trendEnabled: false };
  } catch { return DEFAULTS; }
}

const lastValid = (list: Measurement[]) => {
  for (let i = list.length - 1; i >= 0; i--) if (list[i].sensorOk && list[i].level !== null) return list[i];
  return null;
};

export default function App() {
  const baselineVariant = new URLSearchParams(window.location.search).get("variant") === "baseline";
  const demoActive = isDemoEnabled();
  const { theme, toggleTheme } = useTheme();
  const [page, setPage] = useState<Page>("Dashboard");
  const [activeDeviceId, setActiveDeviceId] = useState<string>(defaultDeviceId);
  const [now, setNow] = useState(new Date());
  const [seed] = useState(() => Date.now());
  const [demoMeasurements, setDemoMeasurements] = useState<Measurement[]>(() => (demoActive ? makeMeasurements(seed) : []));
  const [demoEvents] = useState<DrainEvent[]>(() => (demoActive ? makeEvents(seed) : []));
  const [demoConnEvents] = useState<ConnEvent[]>(() => (demoActive ? makeConnEvents(seed) : []));
  const [savedDemo, setSavedDemo] = useState<Thresholds>(loadThresholds);
  const [changes, setChanges] = useState<ConfigChange[]>(() => demoActive ? [
    { id: 1, timestamp: new Date(seed - 2 * 60000).toISOString(), parameter: "Warning Threshold", oldValue: "12 cm", newValue: "15 cm", by: "User" },
    { id: 2, timestamp: new Date(seed - 2 * 60000).toISOString(), parameter: "Critical Threshold", oldValue: "18 cm", newValue: "20 cm", by: "User" },
    { id: 3, timestamp: new Date(seed - 2 * 86400000).toISOString(), parameter: "Offline Timeout", oldValue: "10 s", newValue: "15 s", by: "User" }
  ] : []);
  const live = useLiveData(apiConfigured, activeDeviceId);

  useEffect(() => { const t = setInterval(() => setNow(new Date()), 1000); return () => clearInterval(t); }, []);
  useEffect(() => { document.documentElement.scrollTop = 0; document.body.scrollTop = 0; }, [page]);

  const refresh = () => {
    if (apiConfigured) { live.refresh(); return; }
    if (demoActive) setDemoMeasurements(makeMeasurements(Date.now()));
  };

  const saveLiveThresholds = async (warning: number, critical: number, adminKey: string) => {
    await putThresholds(warning, critical, adminKey, activeDeviceId);
    await live.refresh();
  };

  const devices: DeviceItem[] = demoActive
    ? [{ id: defaultDeviceId, name: "Main Vessel Sensor", location: "Laboratory Test Vessel - Site A (25 cm)" }]
    : live.devices.length
      ? live.devices
      : [{ id: activeDeviceId, name: activeDeviceId }];

  const measurements = demoActive ? demoMeasurements : live.measurements;
  const events = demoActive ? demoEvents : live.events;
  const connEvents: ConnEvent[] = demoActive
    ? demoConnEvents
    : live.events.filter(e => e.online !== undefined).map(e => ({ id: e.id, timestamp: e.timestamp, online: e.online as boolean, details: e.description }));

  const status = live.status;
  const demoLatest = demoMeasurements.length ? demoMeasurements[demoMeasurements.length - 1] : null;
  const demoValid = lastValid(demoMeasurements);

  const unconfiguredError = !apiConfigured && !demoActive ? "API base URL is not configured (set VITE_API_BASE_URL or VITE_DEMO_MODE=true)." : null;
  const apiNote = apiConfigured ? live.statusError : unconfiguredError;

  const assessment: Assessment = demoActive
    ? { condition: "current", isCurrent: true, validAgeSec: demoValid ? Math.max(0, Math.round((now.getTime() - new Date(demoValid.timestamp).getTime()) / 1000)) : null }
    : apiConfigured
      ? assess({ status, fetchedAt: live.fetchedAt, backendDown: live.statusError !== null, nowMs: now.getTime() })
      : { condition: "backend_down", isCurrent: false, validAgeSec: null };
  const { condition, isCurrent, validAgeSec } = assessment;
  const contactKnown = demoActive ? true : condition !== "connecting" && condition !== "backend_down";

  const thresholdsKnown = demoActive ? true : status !== null;
  const saved: Thresholds = demoActive
    ? savedDemo
    : { warning: status?.thresholds.warning_cm ?? WARN_DEFAULT, critical: status?.thresholds.critical_cm ?? CRIT_DEFAULT, offlineTimeout: OFFLINE_TIMEOUT_SEC, trendEnabled: false };
  const warn = saved.warning;
  const crit = saved.critical;

  const level = demoActive ? (demoValid?.level ?? null) : (status?.level_cm ?? null);
  const state: DrainState = demoActive ? (stateFor(level, warn, crit) as DrainState) : (status?.state ?? "NO_DATA");
  const online = demoActive ? true : (contactKnown && status ? status.online : null);
  const sensorOk = demoActive ? (demoLatest?.sensorOk ?? null) : (contactKnown && status ? status.latest_sensor_ok : null);
  const lastValidTs = demoActive ? (demoValid?.timestamp ?? null) : (status?.last_valid_at ?? null);
  const lastSeenTs = demoActive ? (demoLatest?.timestamp ?? null) : (status?.last_seen_at ?? null);
  const lastTs = lastSeenTs ?? (measurements.length ? measurements[measurements.length - 1].timestamp : new Date(seed).toISOString());

  const validList = measurements.filter(m => m.sensorOk && m.level !== null);
  const delta = isCurrent && level !== null && validList.length >= 2
    ? r1((validList[validList.length - 1].level as number) - (validList[validList.length - 2].level as number))
    : null;

  const eta = !demoActive && isCurrent && status?.trend?.eta_to_critical_sec != null
    ? Math.round(status.trend.eta_to_critical_sec / 60)
    : null;

  const etaReason = demoActive
    ? "Forecast is computed by the backend server only (disabled in demo mode)."
    : condition === "backend_down"
      ? "Backend unavailable — cannot retrieve trend forecast."
      : condition === "connecting"
        ? "Waiting for server response."
        : status?.trend?.unavailable_reason ?? (eta === null ? "Insufficient valid rising data." : null);

  const pump: PumpStatus | null = demoActive
    ? {
        mode: "simulated",
        state: state === "CRITICAL" ? "ON" : state === "NO_DATA" ? "INHIBITED" : "OFF",
        reason: state === "CRITICAL"
          ? "Critical water level reached (demo simulation)"
          : state === "WARNING"
            ? "Warning zone: holding previous state (OFF)"
            : "Water level is within normal range (demo simulation)"
      }
    : condition === "backend_down" || condition === "connecting"
      ? null
      : status?.pump ?? null;

  const modeLabel = demoActive ? "Demo / Mock Data" : condition === "backend_down" ? "Server unavailable" : "Live";
  const hasActiveAlert = events.some(e => e.severity === "CRITICAL" || e.severity === "WARNING");

  const ctx: Ctx = {
    deviceId: activeDeviceId,
    devices,
    setDeviceId: setActiveDeviceId,
    level,
    warn,
    crit,
    state,
    condition,
    isCurrent,
    online,
    sensorOk,
    lastTs,
    lastValidTs,
    lastSeenTs,
    validAgeSec,
    delta,
    eta,
    etaReason,
    pump,
    measurements,
    events,
    connEvents,
    now,
    saved,
    setSaved: setSavedDemo,
    changes,
    setChanges,
    refresh,
    isLive: !demoActive,
    thresholdsKnown,
    setPage,
    apiNote,
    historyNote: demoActive ? null : live.historyError,
    eventsNote: demoActive ? null : live.eventsError,
    saveLiveThresholds,
    theme
  };

  if (baselineVariant) {
    return (
      <div className="app">
        <header className="top">
          <div className="top-inner">
            <div className="brand">
              <BrandEmblem />
              <span className="brand-text">
                <span className="brand-name">Smart Drainage System</span>
                <span className="brand-tag">Hydro-Telemetry</span>
              </span>
            </div>
            <div className="top-r">
              <button
                className="theme-toggle"
                onClick={toggleTheme}
                aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
                aria-pressed={theme === "dark"}
              >
                {theme === "dark" ? <Sun size={15} aria-hidden="true" /> : <Moon size={15} aria-hidden="true" />}
                <span>{theme === "dark" ? "Light" : "Dark"}</span>
              </button>
            </div>
          </div>
        </header>
        <main className="main solo" id="main" tabIndex={-1}><BaselineDashboard {...ctx} /></main>
      </div>
    );
  }

  return (
    <div className="app">
      <a className="skip" href="#main">Skip to main content</a>
      <header className="top">
        <div className="top-inner">
          <div className="brand">
            <BrandEmblem />
            <span className="brand-text">
              <span className="brand-name">Smart Drainage</span>
              <span className="brand-tag">Hydro-Telemetry</span>
            </span>
          </div>
          <div className="nav-dock">
            <nav aria-label="Main">
              {NAV.map(({ label, icon: Icon }) => (
                <button
                  key={label}
                  className={page === label ? "nav active" : "nav"}
                  onClick={() => setPage(label)}
                  aria-current={page === label ? "page" : undefined}
                >
                  <Icon size={16} strokeWidth={page === label ? 2.25 : 1.9} aria-hidden="true" />
                  {label}
                </button>
              ))}
            </nav>
          </div>
          <div className="top-r">
            <span className={`mode ${!demoActive && condition !== "backend_down" ? "live" : ""}`}>
              <i className={`dot ${demoActive ? "blue" : condition === "backend_down" ? "red" : "green pulse"}`} aria-hidden="true" />
              {modeLabel}
            </span>
            <span className="onl">
              <i className={`dot ${online === null ? "gray" : online ? "green pulse" : "red"}`} aria-hidden="true" />
              {online === null ? "Unknown" : online ? "Online" : "Offline"}
            </span>
            <button
              className="theme-toggle"
              onClick={toggleTheme}
              aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
              aria-pressed={theme === "dark"}
            >
              {theme === "dark" ? <Sun size={15} aria-hidden="true" /> : <Moon size={15} aria-hidden="true" />}
              <span>{theme === "dark" ? "Light" : "Dark"}</span>
            </button>
            <button className="icon-btn" aria-label="Notifications" onClick={() => setPage("Events")}>
              <Bell size={17} aria-hidden="true" />
              {hasActiveAlert && <span className="notif-pip" aria-hidden="true" />}
            </button>
          </div>
        </div>
      </header>
      <main className="main" id="main" tabIndex={-1}>
        {page === "Dashboard" && <Dashboard {...ctx} />}
        {page === "History" && <HistoryPage {...ctx} />}
        {page === "Events" && <EventsPage {...ctx} />}
        {page === "Device Status" && <DevicePage {...ctx} />}
        {page === "Threshold Settings" && <SettingsPage key={`${activeDeviceId}-${String(thresholdsKnown)}`} {...ctx} />}
      </main>
    </div>
  );
}
