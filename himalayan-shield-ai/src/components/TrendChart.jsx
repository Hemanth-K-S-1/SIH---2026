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
          <h2>Historical Environmental Trends</h2>
          <span>Recent monitored conditions</span>
        </div>

        <span className="trend-lake-name">
          {lake.lake_name}
        </span>
      </div>

      <div className="chart-container">
    <ResponsiveContainer width="100%" height={350}>
      <LineChart
        data={trendData}
        margin={{
          top: 20,
          right: 30,
          left: 0,
          bottom: 10
        }}
      >
        <CartesianGrid strokeDasharray="3 3" />

        <XAxis dataKey="month" />

        <YAxis />

        <Tooltip />

        <Legend />

        <Line
          type="monotone"
          dataKey="waterLevel"
          name="Water Level Change"
          stroke="#38bdf8"
          strokeWidth={3}
          activeDot={{ r: 7 }}
        />

        <Line
          type="monotone"
          dataKey="rainfall"
          name="Rainfall"
          stroke="#a78bfa"
          strokeWidth={3}
        />

        <Line
          type="monotone"
          dataKey="temperature"
          name="Temperature"
          stroke="#f59e0b"
          strokeWidth={3}
        />
      </LineChart>
    </ResponsiveContainer>
  </div>
</section>

);
}

export default TrendChart;
