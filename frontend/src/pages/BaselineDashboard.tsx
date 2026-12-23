import { Droplet } from "lucide-react";
import type { Ctx } from "../types/telemetry";
import { LevelChart } from "../components/LevelChart";
import { Card, Title } from "../ui";

export default function BaselineDashboard(c: Ctx) {
  return (
    <>
      <Title>Water Level</Title>
      <Card className="kpi">
        <Droplet size={26} className="kpi-i blue" />
        <div className="kpi-b">
          <div className="kpi-l">Water Level</div>
          <div className="kpi-v">{c.level ?? "—"}<small> cm</small></div>
        </div>
      </Card>
      <Card title="Water Level History">
        <LevelChart data={c.measurements} warn={c.warn} crit={c.crit} height={380} />
      </Card>
    </>
  );
}
