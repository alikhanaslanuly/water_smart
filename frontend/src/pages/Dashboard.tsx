import { useMemo, useState } from "react";
import { AlertTriangle, Clock3, Droplet, FileText, Gauge, Power, Radio, TrendingUp, Wifi } from "lucide-react";
import type { Ctx, DrainEvent, Measurement } from "../types/telemetry";
import { Banner, Dot, StatusBadge } from "../components/StatusBadge";
import { LevelChart, yScaleFor } from "../components/LevelChart";
import { TankGauge } from "../components/TankGauge";
import { CapsuleMeter, RangePills, Sparkline } from "../components/MicroViz";
import { Card, DateStamp, Kpi, Select, Title } from "../ui";
import { RANGES, fmtAge, fmtDate, fmtHMS, fmtShortDT, r1, rangeHours } from "../format";

export default function Dashboard(c: Ctx) {
  const [range, setRange] = useState("Last 6 hours");
  const h = rangeHours(range);
  const data = useMemo(
    () => c.measurements.filter((m: Measurement) => new Date(m.timestamp).getTime() >= new Date(c.lastTs).getTime() - h * 3600000),
    [c.measurements, c.lastTs, h]
  );
  const recent = c.events.slice(0, 4);
  const sparkValues = useMemo(
    () => c.measurements.filter(m => m.sensorOk && m.level !== null).slice(-18).map(m => m.level as number),
    [c.measurements]
  );

  const scaleMax = yScaleFor(c.crit, c.level ?? 0).max;
  const pctScale = c.level !== null ? Math.min(100, Math.max(0, (c.level / scaleMax) * 100)) : 0;
  const warnPos = Math.min(98, (c.warn / scaleMax) * 100);
  const critPos = Math.min(98, (c.crit / scaleMax) * 100);
  const pctCrit = c.level !== null && c.crit > 0 ? Math.min(100, Math.round((c.level / c.crit) * 100)) : 0;
  const margin = c.level !== null ? r1(c.crit - c.level) : null;
  const stateTone = c.state === "CRITICAL" ? "critical" : c.state === "WARNING" ? "warning" : c.state === "NO_DATA" ? "unknown" : "normal";
  const meterTone = c.state === "CRITICAL" ? "critical" : c.state === "WARNING" ? "warning" : "normal";
  const pumpKind = !c.pump ? "info" : c.pump.state === "ON" ? "critical" : c.pump.state === "INHIBITED" ? "warning" : "online";
  const deviceIds = c.devices.map(d => d.id);

  return (
    <>
      <Title
        eyebrow="Live Telemetry Overview"
        right={
          <div className="title-meta">
            {deviceIds.length > 1 ? (
              <Select label="" ariaLabel="Select device" value={c.deviceId} onChange={c.setDeviceId} options={deviceIds} />
            ) : (
              <span className="channel-chip">
                <Radio size={14} aria-hidden="true" />
                <strong>{c.deviceId}</strong> · Site A
              </span>
            )}
            <DateStamp now={c.now} />
          </div>
        }
      >
        Dashboard
      </Title>
      <Banner state={c.state} condition={c.condition} level={c.level} lastValidTs={c.lastValidTs} validAgeSec={c.validAgeSec} apiNote={c.apiNote} />

      <div className="bento-top">
        <div className="card hero-card">
          <div className="kpi-top">
            <div className="kpi-l">{c.isCurrent ? "Current Water Level" : "Last Valid Water Level"}</div>
            <span className={`kpi-icon-box ${stateTone === "critical" ? "red" : stateTone === "warning" ? "orange" : "blue"}`} aria-hidden="true">
              <Droplet size={16} />
            </span>
          </div>
          <div className="hero-card-row">
            <div>
              <div className="hero-big">
                {c.level ?? "—"}
                <small>cm</small>
              </div>
              <div className="hero-sub-row">
                {c.delta !== null && <span className="delta">{c.delta >= 0 ? "↑ +" : "↓ "}{c.delta} cm</span>}
                <span className="kpi-s">{c.delta !== null ? "vs last reading" : c.isCurrent ? "awaiting next sample" : "not current"}</span>
              </div>
            </div>
            <Sparkline values={sparkValues} theme={c.theme} tone={stateTone} />
          </div>
          <div>
            <div className="zone-track" aria-hidden="true">
              <div className={`zone-track-fill ${meterTone}`} style={{ width: `${pctScale}%` }} />
              <span className="zone-track-mark" style={{ left: `${warnPos}%` }} />
              <span className="zone-track-mark" style={{ left: `${critPos}%` }} />
            </div>
            <div className="zone-track-labels" aria-hidden="true">
              <span>0 cm</span>
              <span>W {c.warn}</span>
              <span>C {c.crit}</span>
              <span>{scaleMax} cm</span>
            </div>
          </div>
        </div>

        <Kpi
          icon={Clock3}
          label="Last Valid Reading"
          value={c.lastValidTs ? <span className="two">{fmtDate(c.lastValidTs)}<br />{fmtHMS(c.lastValidTs)}</span> : <>—</>}
          sub={c.lastValidTs ? `${fmtAge(c.validAgeSec)} ago` : "No valid reading yet"}
        />
        <Kpi
          icon={Wifi}
          tone={c.online === false ? "red" : c.online ? "green" : "blue"}
          label="Device Status"
          value={
            <>
              {c.online === null ? "Unknown" : c.online ? "Online" : "Offline"}{" "}
              <i className={`dot ${c.online === null ? "gray" : c.online ? "green pulse" : "red"}`} aria-hidden="true" />
            </>
          }
          sub={c.online === null ? "No server data" : c.lastSeenTs ? `Last contact ${fmtHMS(c.lastSeenTs)}` : "No contact yet"}
        />
        <Kpi
          icon={AlertTriangle}
          tone="orange"
          label="Warning Threshold"
          value={c.thresholdsKnown ? <>{c.warn}<small> cm</small></> : <>—</>}
          sub="Advisory limit"
        />
        <Kpi
          icon={AlertTriangle}
          tone="red"
          label="Critical Threshold"
          value={c.thresholdsKnown ? <>{c.crit}<small> cm</small></> : <>—</>}
          sub="Overflow limit"
        />
      </div>

      <div className="grid-dash">
        <Card
          title="Water Level History"
          icon={TrendingUp}
          action={<RangePills value={range} onChange={setRange} options={RANGES} />}
        >
          <LevelChart data={data} warn={c.warn} crit={c.crit} height={445} theme={c.theme} />
        </Card>
        <div className="stack">
          <Card title="Channel Gauge & Forecast" icon={Gauge}>
            <div className="depth-panel">
              <div className="gauge-box">
                <TankGauge level={c.level} warn={c.warn} crit={c.crit} state={c.state} theme={c.theme} height={196} />
              </div>
              <div className="depth-stats">
                <div className="depth-readout">
                  <div className="depth-readout-label">Estimated time to critical</div>
                  {c.eta !== null ? (
                    <div className="eta">
                      {c.eta}
                      <small> min</small>
                    </div>
                  ) : (
                    <div className="eta na">Forecast unavailable</div>
                  )}
                  <p className="muted">{c.eta !== null ? "Server-computed linear trend estimate." : c.etaReason ?? "Forecast unavailable."}</p>
                </div>
                <div className="depth-readout">
                  <div className="depth-readout-label">Critical Headroom</div>
                  <CapsuleMeter percent={pctCrit} segments={14} tone={meterTone} />
                  <div className="depth-meta-row">
                    <span>{c.level !== null ? `${pctCrit}% limit` : "No reading"}</span>
                    <span>
                      {margin === null
                        ? "—"
                        : margin >= 0
                          ? `${margin} cm free`
                          : `+${Math.abs(margin)} cm`}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </Card>
          <Card
            title="Pump Control"
            icon={Power}
            action={<StatusBadge kind="info">Simulation</StatusBadge>}
          >
            <div className="pump-box">
              <div className="pump-head">
                <span className="pump-label">Simulated Actuator State</span>
                <StatusBadge kind={pumpKind}>{c.pump ? c.pump.state : "NO DATA"}</StatusBadge>
              </div>
              <p className="muted">{c.pump ? c.pump.reason : "Pump status unavailable (no current server response)."}</p>
            </div>
          </Card>
          <Card
            title="Recent Events"
            icon={FileText}
            action={<button className="link" onClick={() => c.setPage("Events")}>View All</button>}
          >
            <ul className="recent">
              {recent.map((e: DrainEvent) => (
                <li key={e.id}>
                  <Dot s={e.severity} />
                  <div>
                    <span className="muted">{fmtShortDT(e.timestamp)}</span>
                    <p>{e.description}</p>
                  </div>
                </li>
              ))}
              {!recent.length && <li className="muted">No recent events recorded.</li>}
            </ul>
          </Card>
        </div>
      </div>
    </>
  );
}
