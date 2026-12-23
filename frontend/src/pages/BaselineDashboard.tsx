import { Droplet } from "lucide-react";
import type { Ctx } from "../types/telemetry";
import { LevelChart } from "../components/LevelChart";
import { Card, Title } from "../ui";

export default function BaselineDashboard(c: Ctx) {
  return (
    <>
      <Title>Water Level</Title>
      <Card className="kpi tone-blue hero-kpi">
        <div className="kpi-top">
          <div className="kpi-l">Water Level</div>
          <span className="kpi-icon-box blue" aria-hidden="true">
            <Droplet size={16} />
          </span>
        </div>
        <div className="kpi-b">
          <div className="kpi-v">{c.level ?? "—"}<small> cm</small></div>
        </div>
      </Card>
      <Card title="Water Level History">
        <LevelChart data={c.measurements} warn={c.warn} crit={c.crit} height={380} theme={c.theme} showLegend={false} />
      </Card>
    </>
  );
}
