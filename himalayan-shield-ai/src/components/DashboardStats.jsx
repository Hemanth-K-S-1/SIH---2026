import {
Database,
AlertTriangle,
TriangleAlert,
CircleCheck
} from "lucide-react";

function DashboardStats({ lakes }) {
const totalLakes = lakes.length;

const criticalCount = lakes.filter(
(lake) => lake.risk_level === "CRITICAL"
).length;

const warningCount = lakes.filter(
(lake) => lake.risk_level === "WARNING"
).length;

const safeCount = lakes.filter(
(lake) => lake.risk_level === "SAFE"
).length;

const stats = [
{
label: "Lakes Monitored",
value: totalLakes,
icon: <Database size={24} />,
type: "total"
},
{
label: "Critical Risk",
value: criticalCount,
icon: <AlertTriangle size={24} />,
type: "critical"
},
{
label: "Warning Level",
value: warningCount,
icon: <TriangleAlert size={24} />,
type: "warning"
},
{
label: "Safe Lakes",
value: safeCount,
icon: <CircleCheck size={24} />,
type: "safe"
}
];

return (
    <section className="dashboard-stats">
      {stats.map((stat) => (
        <div className={`stat-card ${stat.type}`} key={stat.label}>
          <div className="stat-icon">
            {stat.icon}
          </div>

          <div>
            <p>{stat.label}</p>
            <h2>{stat.value}</h2>
          </div>
        </div>
      ))}
    </section>
  );
}

export default DashboardStats;
