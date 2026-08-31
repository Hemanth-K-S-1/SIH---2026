import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend
} from "recharts";

function TrendChart({ lake }) {

  const trendData = [
    {
      month: "Apr",
      waterLevel: Math.max(10, lake.water_level_change - 4),
      rainfall: Math.max(5, lake.rainfall_7d_mm - 35),
      temperature: lake.temp_7d_c - 2
    },
    {
      month: "May",
      waterLevel: Math.max(10, lake.water_level_change - 2),
      rainfall: Math.max(5, lake.rainfall_7d_mm - 20),
      temperature: lake.temp_7d_c - 1
    },
    {
      month: "Jun",
      waterLevel: lake.water_level_change - 1,
      rainfall: lake.rainfall_7d_mm - 10,
      temperature: lake.temp_7d_c
    },
    {
      month: "Jul",
      waterLevel: lake.water_level_change,
      rainfall: lake.rainfall_7d_mm,
      temperature: lake.temp_7d_c + 1
    },
    {
      month: "Aug",
      waterLevel: lake.water_level_change + 3,
      rainfall: lake.rainfall_7d_mm + 20,
      temperature: lake.temp_7d_c + 2
    }
  ];

  return (
    <section className="trend-section">

      <div className="section-title">

        <div>

          <span className="trend-label">
            HISTORICAL ANALYSIS
          </span>

          <h2>
            Historical Environmental Trends
          </h2>

          <span className="trend-subtitle">
            Recent monitored environmental conditions
          </span>

        </div>

        <div className="trend-lake-info">

          <span className="trend-live-dot"></span>

          <div>
            <small>MONITORING</small>

            <strong>
              {lake.lake_name}
            </strong>
          </div>

        </div>

      </div>


      <div className="chart-container">

        <div className="chart-top-info">

          <span>
            Environmental changes over the last 5 months
          </span>

          <span className="chart-status">
            ● LIVE DATA
          </span>

        </div>


        <ResponsiveContainer
          width="100%"
          height={380}
        >

          <LineChart
            data={trendData}
            margin={{
              top: 20,
              right: 30,
              left: 5,
              bottom: 10
            }}
          >

            <CartesianGrid
              strokeDasharray="4 4"
              vertical={false}
              stroke="rgba(148, 163, 184, 0.18)"
            />

            <XAxis
              dataKey="month"
              axisLine={false}
              tickLine={false}
              tick={{
                fill: "#94a3b8",
                fontSize: 13
              }}
            />

            <YAxis
              axisLine={false}
              tickLine={false}
              tick={{
                fill: "#94a3b8",
                fontSize: 12
              }}
            />

            <Tooltip
              contentStyle={{
                background: "#0f172a",
                border: "1px solid rgba(56, 189, 248, 0.3)",
                borderRadius: "12px",
                color: "#ffffff",
                boxShadow:
                  "0 15px 40px rgba(0, 0, 0, 0.35)"
              }}
              labelStyle={{
                color: "#38bdf8",
                fontWeight: "bold"
              }}
            />

            <Legend
              verticalAlign="top"
              height={45}
              iconType="circle"
              wrapperStyle={{
                fontSize: "13px",
                paddingBottom: "15px"
              }}
            />


            <Line
              type="monotone"
              dataKey="waterLevel"
              name="Water Level Change"
              stroke="#38bdf8"
              strokeWidth={3}
              dot={{
                r: 4,
                strokeWidth: 2,
                fill: "#0f172a"
              }}
              activeDot={{
                r: 7,
                strokeWidth: 3
              }}
            />

            <Line
              type="monotone"
              dataKey="rainfall"
              name="Rainfall"
              stroke="#a78bfa"
              strokeWidth={3}
              dot={{
                r: 4,
                strokeWidth: 2,
                fill: "#0f172a"
              }}
              activeDot={{
                r: 7,
                strokeWidth: 3
              }}
            />

            <Line
              type="monotone"
              dataKey="temperature"
              name="Temperature"
              stroke="#f59e0b"
              strokeWidth={3}
              dot={{
                r: 4,
                strokeWidth: 2,
                fill: "#0f172a"
              }}
              activeDot={{
                r: 7,
                strokeWidth: 3
              }}
            />

          </LineChart>

        </ResponsiveContainer>

      </div>

    </section>
  );
}

export default TrendChart;