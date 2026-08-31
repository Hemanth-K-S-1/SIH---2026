import { useEffect, useState } from "react";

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

import { getLakeHistory } from "../services/api";


function TrendChart({ lake }) {

  const [trendData, setTrendData] = useState([]);
  const [loading, setLoading] = useState(false);


  useEffect(() => {

    async function loadHistory() {

      if (!lake?.lake_id) {
        setTrendData([]);
        return;
      }

      try {

        setLoading(true);

        const data = await getLakeHistory(lake.lake_id);

        if (data && data.length > 0) {

          const formattedData = data.map((reading) => {

            const rawDate =
              reading.observation_date ||
              reading.recorded_at;

            const date = new Date(rawDate);

            return {

              date: isNaN(date.getTime())
                ? rawDate
                : date.toLocaleDateString("en-IN", {
                    day: "2-digit",
                    month: "short"
                  }),

              rainfall:
                reading.rainfall_7d_mm ?? 0,

              temperature:
                reading.temp_7d_c ?? 0,

              areaChange:
                reading.lake_area_change_pct ?? 0

            };

          });

          setTrendData(formattedData);

        } else {

          setTrendData([]);

        }

      } catch (error) {

        console.error(
          "Unable to load lake history:",
          error
        );

        setTrendData([]);

      } finally {

        setLoading(false);

      }

    }

    loadHistory();

  }, [lake?.lake_id]);


  if (!lake) return null;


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
            Real historical observations from monitoring database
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
            Environmental changes across recorded observations
          </span>

          <span className="chart-status">

            {loading
              ? "● LOADING DATA"
              : "● DATABASE DATA"}

          </span>

        </div>


        {loading ? (

          <div
            style={{
              height: "380px",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#94a3b8"
            }}
          >
            Loading historical observations...
          </div>

        ) : trendData.length === 0 ? (

          <div
            style={{
              height: "380px",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#94a3b8"
            }}
          >
            No historical observations available for this lake.
          </div>

        ) : (

          <ResponsiveContainer
            width="100%"
            height={380}
          >

            <LineChart
              data={trendData}
              margin={{
                top: 20,
                right: 50,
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
                dataKey="date"
                axisLine={false}
                tickLine={false}
                tick={{
                  fill: "#94a3b8",
                  fontSize: 13
                }}
              />


              {/* Rainfall Axis */}

              <YAxis
                yAxisId="rainfall"
                axisLine={false}
                tickLine={false}
                tick={{
                  fill: "#a78bfa",
                  fontSize: 12
                }}
              />


              {/* Temperature Axis */}

              <YAxis
                yAxisId="temperature"
                orientation="right"
                axisLine={false}
                tickLine={false}
                tick={{
                  fill: "#f59e0b",
                  fontSize: 12
                }}
              />


              {/* Area Change Axis - hidden but separate scale */}

              <YAxis
                yAxisId="area"
                hide={true}
              />


              <Tooltip
                contentStyle={{
                  background: "#0f172a",
                  border:
                    "1px solid rgba(56, 189, 248, 0.3)",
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


              {/* Rainfall */}

              <Line
                yAxisId="rainfall"
                type="monotone"
                dataKey="rainfall"
                name="Rainfall (7 Days)"
                stroke="#a78bfa"
                strokeWidth={3}
                dot={{ r: 4 }}
                activeDot={{ r: 7 }}
              />


              {/* Temperature */}

              <Line
                yAxisId="temperature"
                type="monotone"
                dataKey="temperature"
                name="Temperature (°C)"
                stroke="#f59e0b"
                strokeWidth={3}
                dot={{ r: 4 }}
                activeDot={{ r: 7 }}
              />


              {/* Lake Area Change */}

              <Line
                yAxisId="area"
                type="monotone"
                dataKey="areaChange"
                name="Lake Area Change (%)"
                stroke="#38bdf8"
                strokeWidth={3}
                dot={{ r: 4 }}
                activeDot={{ r: 7 }}
              />

            </LineChart>

          </ResponsiveContainer>

        )}

      </div>

    </section>

  );

}


export default TrendChart;