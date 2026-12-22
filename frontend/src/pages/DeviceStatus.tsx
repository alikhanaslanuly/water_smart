import { useState } from "react";
import {
  BarChart3, CalendarDays, Check, Clock3, Copy, Cpu, Heart, Info, MapPin, TrendingUp, Wifi
} from "lucide-react";
import type { ConnEvent, Ctx } from "../types/telemetry";
import { Banner, StatusBadge } from "../components/StatusBadge";
import { RingGauge } from "../components/MicroViz";
import { Card, Kpi, Select, Title } from "../ui";
import { fmtAge, fmtDate, fmtFull, fmtHMS } from "../format";

export default function DevicePage(c: Ctx) {
  const [copied, setCopied] = useState(false);
  const secAgo = c.lastSeenTs ? Math.max(0, Math.round((c.now.getTime() - new Date(c.lastSeenTs).getTime()) / 1000)) : null;
  const onlineLabel = c.online === null ? "No data" : c.online ? "Online" : "Offline";
  const onlineKind = c.online === null ? "info" : c.online ? "online" : "offline";
  const onlineDot = c.online === null ? "gray" : c.online ? "green pulse" : "red";
  const apiLabel = c.condition === "backend_down" ? "Unavailable" : c.condition === "connecting" ? "Connecting" : "Reachable";
  const apiDetail = c.condition === "backend_down" ? (c.apiNote ?? "No valid response") : c.condition === "connecting" ? "Waiting for response" : "HTTP 200 OK";
  const copy = () => { navigator.clipboard?.writeText(c.deviceId).catch(() => {}); setCopied(true); setTimeout(() => setCopied(false), 1200); };
  const activeMeta = c.devices.find(d => d.id === c.deviceId);
  const lastSeq = (() => {
    for (let i = c.measurements.length - 1; i >= 0; i--) {
      if (c.measurements[i].seq !== null) return c.measurements[i].seq;
    }
    return null;
  })();

  return (
    <>
      <Title eyebrow="Hardware Diagnostics" right={<Select label="" ariaLabel="Device" value={c.deviceId} onChange={c.setDeviceId} options={c.devices.map(d => d.id)} />}>Device Status</Title>
      {c.isLive && c.condition !== "current" && <Banner state={c.state} condition={c.condition} level={c.level} lastValidTs={c.lastValidTs} validAgeSec={c.validAgeSec} apiNote={c.apiNote} />}
      <Card className="hero">
        <div className="hero-i" aria-hidden="true"><Cpu size={34} /></div>
        <div className="hero-m">
          <h2>{c.deviceId}</h2>
          <span>{activeMeta?.name ?? "Drainage monitoring device"}</span>
          <StatusBadge kind={onlineKind}>{onlineLabel}</StatusBadge>
        </div>
        <div className="hero-s"><MapPin size={18} aria-hidden="true" /><div><span className="muted">Installation Location</span><b>{activeMeta?.location ?? "Laboratory Test Vessel - Site A (25 cm)"}</b></div></div>
        <div className="hero-s"><CalendarDays size={18} aria-hidden="true" /><div><span className="muted">Last Seen</span><b className="big">{c.lastSeenTs ? <>{fmtDate(c.lastSeenTs)}<br />{fmtHMS(c.lastSeenTs)}</> : "No data"}</b></div></div>
      </Card>
      <div className="kpis five">
        <Kpi icon={Wifi} tone={c.online === false ? "red" : c.online ? "green" : "blue"} label="Connection Status" value={<>{onlineLabel} <i className={`dot ${onlineDot}`} aria-hidden="true" /></>} sub={c.online === null ? "No server data" : c.online ? "Connected to server" : "No packet within 15 s"} />
        <Kpi icon={Clock3} label="Last Contact" value={c.lastSeenTs ? <span className="two">{fmtDate(c.lastSeenTs)}<br />{fmtHMS(c.lastSeenTs)}</span> : <>No data</>} sub={secAgo === null ? "No contact yet" : `${secAgo} seconds ago`} />
        <Kpi icon={Clock3} label="Last Valid Reading" value={c.lastValidTs ? <span className="two">{fmtDate(c.lastValidTs)}<br />{fmtHMS(c.lastValidTs)}</span> : <>No data</>} sub={c.lastValidTs ? `${fmtAge(c.validAgeSec)} ago` : "No valid reading yet"} />
        <Kpi icon={Heart} tone={c.sensorOk === false ? "red" : c.sensorOk ? "green" : "blue"} label="Sensor Health"
          value={<>{c.sensorOk === null ? "No data" : c.sensorOk ? "Valid" : "Fault"} <i className={`dot ${c.sensorOk === null ? "gray" : c.sensorOk ? "green" : "red"}`} aria-hidden="true" /></>}
          sub={c.sensorOk === null ? "No sensor telemetry" : c.sensorOk ? "Latest reading valid" : "Latest reading invalid"} />
        <Kpi icon={BarChart3} label="Delivery Ratio" value="No data" sub="Not provided by API" visual={<RingGauge percent={null} theme={c.theme} />} />
      </div>
      <div className="grid-dev">
        <Card title="Connectivity & Message Delivery" icon={TrendingUp}>
          <div className="chart-empty" style={{ height: 290 }}>Delivery rate series is not provided by the API (No data).</div>
        </Card>
        <Card title="Device Information" icon={Info}>
          <dl className="info">
            <dt>Device ID</dt><dd>{c.deviceId} <button className="icon-btn sm" onClick={copy} aria-label="Copy device ID">{copied ? <Check size={14} aria-hidden="true" /> : <Copy size={14} aria-hidden="true" />}</button></dd>
            <dt>Firmware Version</dt><dd>No data</dd>
            <dt>Last Sequence</dt><dd>{lastSeq !== null ? lastSeq.toLocaleString("en-US") : "No data"}</dd>
            <dt>Last Valid Reading</dt><dd>{c.lastValidTs ? fmtFull(c.lastValidTs) : "No data"}</dd>
            <dt>Last Contact</dt><dd>{c.lastSeenTs ? fmtFull(c.lastSeenTs) : "No data"}</dd>
            <dt>API Status</dt><dd><i className={`dot ${c.isLive ? (c.condition === "backend_down" ? "red" : c.condition === "connecting" ? "gray" : "green") : "gray"}`} aria-hidden="true" /><span>{c.isLive ? apiLabel : "Demo mode"}<small>{c.isLive ? apiDetail : "Explicit VITE_DEMO_MODE=true"}</small></span></dd>
            <dt>Offline Timeout</dt><dd>{c.saved.offlineTimeout} s</dd>
          </dl>
        </Card>
      </div>
      <Card title="Connectivity Events" icon={Clock3} action={<button className="link" onClick={() => c.setPage("Events")}>View All</button>} className="tbl">
        <div className="scroll"><table>
          <caption className="sr-only">Connectivity events</caption>
          <thead><tr><th scope="col">Time</th><th scope="col">Event</th><th scope="col">Details</th></tr></thead>
          <tbody>{c.connEvents.slice(0, 20).map((e: ConnEvent) => (
            <tr key={e.id}>
              <td className="nw"><span className="st"><i className={`dot ${e.online ? "green" : "red"}`} aria-hidden="true" />{fmtFull(e.timestamp)}</span></td>
              <td><StatusBadge kind={e.online ? "online" : "offline"}>{e.online ? "Online" : "Offline"}</StatusBadge></td>
              <td>{e.details}</td>
            </tr>))}
            {!c.connEvents.length && <tr><td colSpan={3} className="empty">No connectivity events recorded.</td></tr>}</tbody></table></div>
      </Card>
    </>
  );
}
