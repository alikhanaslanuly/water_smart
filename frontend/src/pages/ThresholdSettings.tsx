import { useId, useState } from "react";
import {
  BarChart3, FileText, Info, RotateCcw, Save, Settings
} from "lucide-react";
import {
  Area, AreaChart, CartesianGrid, ReferenceArea, ReferenceLine, ResponsiveContainer, XAxis, YAxis
} from "recharts";
import type { ConfigChange, Ctx, Measurement, Thresholds } from "../types/telemetry";
import { CRIT_DEFAULT, WARN_DEFAULT } from "../data";
import { buildChartSeries, yScaleFor } from "../components/LevelChart";
import { Card, Notice, Title } from "../ui";
import { fmtShortDT, xTick } from "../format";
import { chartPalette } from "../theme";

function ThresholdField({ id, label, value, unit, hint, err, onChange, readOnly = false }: { id: string; label: string; value: string; unit: string; hint: string; err: string | null; onChange: (v: string) => void; readOnly?: boolean }) {
  return (
    <div className="sf">
      <label htmlFor={id}>{label}</label>
      <div className={`num ${err ? "err" : ""}`}>
        <input id={id} inputMode="decimal" value={value} readOnly={readOnly} onChange={e => onChange(e.target.value)} aria-invalid={!!err} aria-describedby={`${id}-hint`} />
        <span>{unit}</span>
      </div>
      <p id={`${id}-hint`} className={err ? "hint bad" : "hint"}><Info size={14} aria-hidden="true" />{err ?? hint}</p>
    </div>
  );
}

export default function SettingsPage(c: Ctx) {
  const uid = useId().replace(/:/g, "");
  const pal = chartPalette(c.theme);
  const [draft, setDraft] = useState({ warning: String(c.saved.warning), critical: String(c.saved.critical), timeout: String(c.saved.offlineTimeout) });
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [adminKey, setAdminKey] = useState("");
  const [busy, setBusy] = useState(false);
  const w = Number(draft.warning), k = Number(draft.critical), t = Number(draft.timeout);
  const eW = draft.warning.trim() === "" || !(w > 0) ? "Must be a positive value greater than 0." : null;
  const eK = draft.critical.trim() === "" || !(k > 0) ? "Must be a positive value." : !eW && k <= w ? "Must be greater than the warning threshold." : null;
  const eT = draft.timeout.trim() === "" || !(t > 0) ? "Must be a positive value." : null;
  const valid = !eW && !eK && (c.isLive || !eT);
  const canSave = valid && !busy && (!c.isLive || (c.thresholdsKnown && adminKey.trim() !== ""));
  const previewW = valid ? w : c.saved.warning, previewK = valid ? k : c.saved.critical;
  const inRangeData: Measurement[] = c.measurements;
  const series = buildChartSeries(inRangeData);
  const maxVal = series.reduce((acc, p) => (p.level !== null && p.level > acc ? p.level : acc), 0);
  const scale = yScaleFor(previewK, maxVal);

  const logChanges = (next: Thresholds, by: string) => {
    const now = new Date().toISOString();
    const log: ConfigChange[] = [];
    const add = (parameter: string, o: string, n: string) => o !== n && log.push({ id: Date.now() + log.length, timestamp: now, parameter, oldValue: o, newValue: n, by });
    add("Warning Threshold", `${c.saved.warning} cm`, `${next.warning} cm`);
    add("Critical Threshold", `${c.saved.critical} cm`, `${next.critical} cm`);
    if (!c.isLive) {
      add("Offline Timeout", `${c.saved.offlineTimeout} s`, `${next.offlineTimeout} s`);
    }
    c.setChanges((p: ConfigChange[]) => [...log.reverse(), ...p].slice(0, 8));
    return log.length;
  };
  const save = async () => {
    if (!valid) { setMsg({ ok: false, text: "Fix the highlighted fields before saving." }); return; }
    if (c.isLive) {
      if (w === c.saved.warning && k === c.saved.critical) { setMsg({ ok: true, text: "No changes to save." }); return; }
      setBusy(true);
      try {
        await c.saveLiveThresholds(w, k, adminKey.trim());
        logChanges({ ...c.saved, warning: w, critical: k }, "Admin");
        setMsg({ ok: true, text: "Saved on the server." });
      } catch (e) {
        setMsg({ ok: false, text: e instanceof Error ? e.message : "Threshold update failed. Saved values are unchanged." });
      } finally {
        setBusy(false);
      }
      return;
    }
    const next: Thresholds = { warning: w, critical: k, offlineTimeout: t, trendEnabled: false };
    const count = logChanges(next, "User");
    c.setSaved(next);
    try { localStorage.setItem("drainage-thresholds", JSON.stringify(next)); } catch { void 0; }
    setMsg({ ok: true, text: count ? "Saved locally (demo mode — not sent to a device)." : "No changes to save." });
  };
  const reset = () => {
    setDraft(c.isLive
      ? { warning: String(c.saved.warning), critical: String(c.saved.critical), timeout: "15" }
      : { warning: String(WARN_DEFAULT), critical: String(CRIT_DEFAULT), timeout: "15" });
    setMsg(null);
  };
  return (
    <>
      <Title eyebrow="System Calibration" sub="Configure water level thresholds and system parameters for the 25 cm laboratory vessel.">Threshold Settings</Title>
      {c.isLive && !c.thresholdsKnown && <Notice>Current thresholds have not been received from the server, so they cannot be edited yet.</Notice>}
      <div className="grid-set">
        <Card title="Threshold Configuration" icon={Settings} className="form">
          <ThresholdField id="th-warning" label="Warning Threshold" value={draft.warning} onChange={v => { setDraft({ ...draft, warning: v }); setMsg(null); }} unit="cm" hint="Must be a positive value greater than 0 (default 15 cm)." err={eW} />
          <ThresholdField id="th-critical" label="Critical Threshold" value={draft.critical} onChange={v => { setDraft({ ...draft, critical: v }); setMsg(null); }} unit="cm" hint="Must be greater than the warning threshold (default 20 cm)." err={eK} />
          <ThresholdField id="th-timeout" label="Offline Timeout" value={draft.timeout} readOnly={c.isLive} onChange={v => { setDraft({ ...draft, timeout: v }); setMsg(null); }} unit="s" hint={c.isLive ? "Fixed by the server configuration (15 s) and not editable here." : "Time in seconds before a device is considered offline (default 15 s)."} err={c.isLive ? null : eT} />
          <div className="sf">
            <p className="hint"><Info size={14} aria-hidden="true" />Trend estimation is computed by the backend server only; the browser never computes forecasts locally.</p>
          </div>
          {c.isLive && (
            <div className="sf">
              <label htmlFor="th-key">Admin key</label>
              <div className="num"><input id="th-key" type="password" autoComplete="off" value={adminKey} onChange={e => { setAdminKey(e.target.value); setMsg(null); }} aria-describedby="th-key-hint" /></div>
              <p id="th-key-hint" className="hint"><Info size={14} aria-hidden="true" />Required to change thresholds. Kept in memory only and sent as X-API-Key.</p>
            </div>
          )}
          {msg && <div className={`msg ${msg.ok ? "ok" : "bad"}`} role="status">{msg.text}</div>}
          <div className="actions">
            <button className="btn primary lg" onClick={save} disabled={!canSave}><Save size={17} aria-hidden="true" />{busy ? "Saving…" : "Save Changes"}</button>
            <button className="btn outline lg" onClick={reset}><RotateCcw size={17} aria-hidden="true" />Reset to Default</button>
          </div>
        </Card>
        <div className="stack">
          <Card title="Threshold Preview" icon={BarChart3}>
            {!series.length ? (
              <div className="chart-empty" style={{ height: 330 }}>No readings available for preview.</div>
            ) : (
              <div style={{ height: 330 }}><ResponsiveContainer width="100%" height="100%">
                <AreaChart data={series} margin={{ top: 8, right: 24, left: 0, bottom: 4 }}>
                  <defs>
                    <linearGradient id={`pv-${uid}`} x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor={pal.gradTop} stopOpacity={pal.gradTopOpacity} />
                      <stop offset="100%" stopColor={pal.gradTop} stopOpacity={pal.gradBottomOpacity} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke={pal.grid} strokeDasharray="3 4" vertical={false} />
                  <ReferenceArea y1={previewK} y2={scale.max} fill={pal.critArea} fillOpacity={pal.critAreaOpacity} />
                  <ReferenceArea y1={previewW} y2={previewK} fill={pal.warnArea} fillOpacity={pal.warnAreaOpacity} />
                  <XAxis dataKey="t" tickFormatter={xTick} tick={{ fontSize: 11.5, fill: pal.axis, fontFamily: "var(--font-mono)" }} tickLine={false} axisLine={{ stroke: pal.grid }} minTickGap={50} label={{ value: "Time", position: "insideBottom", offset: -2, fontSize: 11.5, fill: pal.axis, fontFamily: "var(--font-mono)" }} height={40} />
                  <YAxis domain={[0, scale.max]} ticks={scale.ticks} tick={{ fontSize: 11.5, fill: pal.axis, fontFamily: "var(--font-mono)" }} tickLine={false} axisLine={false} width={48} label={{ value: "Level (cm)", angle: -90, position: "insideLeft", fontSize: 11.5, fill: pal.axis, fontFamily: "var(--font-mono)", dy: 34 }} />
                  <ReferenceLine y={previewK} stroke={pal.crit} strokeWidth={1.5} strokeDasharray="6 4" label={{ value: `Critical (${previewK} cm)`, position: "insideTopLeft", fill: pal.critLabel, fontSize: 11.5 }} />
                  <ReferenceLine y={previewW} stroke={pal.warn} strokeWidth={1.5} strokeDasharray="6 4" label={{ value: `Warning (${previewW} cm)`, position: "insideTopLeft", fill: pal.warnLabel, fontSize: 11.5 }} />
                  <Area type="monotone" dataKey="level" stroke={pal.stroke} strokeWidth={2.4} fill={`url(#pv-${uid})`} dot={false} connectNulls={false} isAnimationActive={false} />
                </AreaChart></ResponsiveContainer></div>
            )}
            <div className="legend big">
              <span><i className="dot blue" aria-hidden="true" /><div><strong>Normal</strong><small>0 – {previewW} cm</small></div></span>
              <span><i className="dot orange" aria-hidden="true" /><div><strong>Warning</strong><small>{previewW} – {previewK} cm</small></div></span>
              <span><i className="dot red" aria-hidden="true" /><div><strong>Critical</strong><small>&gt; {previewK} cm</small></div></span>
            </div>
          </Card>
          <Card title="Recent Configuration Changes" icon={FileText} action={<button className="link" onClick={() => c.setPage("Events")}>View All</button>} className="tbl">
            <div className="scroll"><table>
              <caption className="sr-only">Recent configuration changes</caption>
              <thead><tr><th scope="col">Date &amp; Time</th><th scope="col">Parameter</th><th scope="col">Old Value</th><th scope="col">New Value</th><th scope="col">Changed By</th></tr></thead>
              <tbody>{c.changes.map((x: ConfigChange) => (
                <tr key={x.id}>
                  <td className="nw">{fmtShortDT(x.timestamp)}</td>
                  <td>{x.parameter}</td>
                  <td className="mono">{x.oldValue}</td>
                  <td className="mono">{x.newValue}</td>
                  <td>{x.by}</td>
                </tr>))}
                {!c.changes.length && <tr><td colSpan={5} className="empty">No configuration changes recorded in this session.</td></tr>}
              </tbody></table></div>
          </Card>
        </div>
      </div>
    </>
  );
}
