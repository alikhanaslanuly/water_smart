import { CalendarDays, ChevronDown, ChevronLeft, ChevronRight, Home, Info } from "lucide-react";
import { fmtHM, fmtTopDate } from "./format";

export function Card({
  title,
  icon: Icon,
  action,
  children,
  className = ""
}: {
  title?: string;
  icon?: typeof Home;
  action?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`card ${className}`}>
      {title && (
        <header className="card-h">
          <h3>
            {Icon && (
              <span className="card-h-icon" aria-hidden="true">
                <Icon size={16} />
              </span>
            )}
            {title}
          </h3>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}

export function Kpi({
  icon: Icon,
  label,
  value,
  sub,
  tone = "blue",
  extra,
  visual,
  hero = false
}: {
  icon: typeof Home;
  label: string;
  value: React.ReactNode;
  sub?: React.ReactNode;
  tone?: string;
  extra?: React.ReactNode;
  visual?: React.ReactNode;
  hero?: boolean;
}) {
  return (
    <div className={`card kpi tone-${tone} ${hero ? "hero-kpi" : ""}`}>
      <div className="kpi-top">
        <div className="kpi-l">{label}</div>
        <span className={`kpi-icon-box ${tone}`} aria-hidden="true">
          <Icon size={16} />
        </span>
      </div>
      <div className="kpi-b">
        <div className="kpi-v-row">
          <div>
            <div className="kpi-v">{value}</div>
            {sub && <div className="kpi-s">{sub}</div>}
          </div>
          {visual}
        </div>
        {extra}
      </div>
    </div>
  );
}

export function Select({
  label,
  icon: Icon,
  value,
  onChange,
  options,
  ariaLabel,
  className = ""
}: {
  label: string;
  icon?: typeof Home;
  value: string;
  onChange: (v: string) => void;
  options: string[];
  ariaLabel?: string;
  className?: string;
}) {
  return (
    <label className={`field ${className}`}>
      <span className="field-l">
        {Icon && <Icon size={13} aria-hidden="true" />}
        {label}
      </span>
      <span className="sel">
        <select value={value} aria-label={label ? undefined : ariaLabel} onChange={e => onChange(e.target.value)}>
          {options.map(o => (
            <option key={o}>{o}</option>
          ))}
        </select>
        <ChevronDown size={15} aria-hidden="true" />
      </span>
    </label>
  );
}

export function Title({
  children,
  right,
  sub,
  eyebrow
}: {
  children: React.ReactNode;
  right?: React.ReactNode;
  sub?: string;
  eyebrow?: string;
}) {
  return (
    <div className="title">
      <div>
        {eyebrow && <div className="title-eyebrow">{eyebrow}</div>}
        <h1>{children}</h1>
        {sub && <p>{sub}</p>}
      </div>
      {right}
    </div>
  );
}

export const DateStamp = ({ now }: { now: Date }) => (
  <div className="datestamp">
    <CalendarDays size={17} aria-hidden="true" />
    <span>
      {fmtTopDate(now)}
      <br />
      {fmtHM(now)}
    </span>
  </div>
);

export function Pager({ pg, pages, setPg, total }: { pg: number; pages: number; setPg: (n: number) => void; total: number }) {
  return (
    <div className="pager" role="navigation" aria-label="Pagination">
      <span className="muted">Showing {total} records</span>
      <button className="pg" disabled={pg === 0} onClick={() => setPg(pg - 1)} aria-label="Previous page">
        <ChevronLeft size={15} aria-hidden="true" />
      </button>
      {Array.from({ length: pages }, (_, i) => (
        <button
          key={i}
          className={`pg ${i === pg ? "on" : ""}`}
          onClick={() => setPg(i)}
          aria-label={`Page ${i + 1}`}
          aria-current={i === pg ? "page" : undefined}
        >
          {i + 1}
        </button>
      ))}
      <button className="pg" disabled={pg >= pages - 1} onClick={() => setPg(pg + 1)} aria-label="Next page">
        <ChevronRight size={15} aria-hidden="true" />
      </button>
    </div>
  );
}

export const Notice = ({ children }: { children: React.ReactNode }) => (
  <div className="notice" role="status">
    <Info size={16} aria-hidden="true" /> <span>{children}</span>
  </div>
);
