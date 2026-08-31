import {
  Waves,
  CloudRain,
  Thermometer,
  Maximize
} from "lucide-react";

function EnvironmentalMetrics({ lake }) {

  // Backend doesn't currently provide water_level_change
  // Using lake area change as a monitoring indicator instead
  const metrics = [
    {
      title: "Lake Area Change",
      value: `${lake.lake_area_change_pct ?? 0}%`,
      subtitle: "Surface expansion",
      icon: <Waves size={28} />
    },
    {
      title: "Rainfall",
      value: `${lake.rainfall_7d_mm ?? 0} mm`,
      subtitle: "Last 7 days",
      icon: <CloudRain size={28} />
    },
    {
      title: "Temperature",
      value: `${lake.temp_7d_c ?? 0}°C`,
      subtitle: "7-day average",
      icon: <Thermometer size={28} />
    },
    {
      title: "Lake Area",
      value:
        lake.area_current_m2
          ? `${(lake.area_current_m2 / 1000000).toFixed(2)} km²`
          : lake.lake_area_m2
          ? `${(lake.lake_area_m2 / 1000000).toFixed(2)} km²`
          : "N/A",
      subtitle: "Current monitored area",
      icon: <Maximize size={28} />
    }
  ];

  return (
    <section className="metrics-section">

      <div className="section-title">
        <h2>Environmental Conditions</h2>

        <span>
          Latest monitored indicators
        </span>
      </div>

      <div className="metrics-grid">

        {metrics.map((metric) => (

          <div
            className="metric-card"
            key={metric.title}
          >

            <div className="metric-icon">
              {metric.icon}
            </div>

            <div>

              <p className="metric-title">
                {metric.title}
              </p>

              <h3>
                {metric.value}
              </h3>

              <span>
                {metric.subtitle}
              </span>

            </div>

          </div>

        ))}

      </div>

    </section>
  );
}

export default EnvironmentalMetrics;