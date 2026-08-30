import { Waves, CloudRain, Thermometer, Maximize } from "lucide-react";

function EnvironmentalMetrics({ lake }) {
const metrics = [
{
title: "Water Level",
value: `↑ ${lake.water_level_change}%`,
subtitle: "Recent change",
icon: <Waves size={28} />
},
{
title: "Rainfall",
value: `${lake.rainfall_7d_mm} mm`,
subtitle: "Last 7 days",
icon: <CloudRain size={28} />
},
{
title: "Temperature",
value: `${lake.temp_7d_c}°C`,
subtitle: "7-day average",
icon: <Thermometer size={28} />
},
{
title: "Lake Area Change",
value: `↑ ${lake.lake_area_change_pct}%`,
subtitle: "Surface expansion",
icon: <Maximize size={28} />
}
];

return (
    <section className="metrics-section">
      <div className="section-title">
        <h2>Environmental Conditions</h2>
        <span>Latest monitored indicators</span>
      </div>

      <div className="metrics-grid">
        {metrics.map((metric) => (
          <div className="metric-card" key={metric.title}>
            <div className="metric-icon">
              {metric.icon}
            </div>

            <div>
              <p className="metric-title">{metric.title}</p>
              <h3>{metric.value}</h3>
              <span>{metric.subtitle}</span>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}

export default EnvironmentalMetrics;
