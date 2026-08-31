import {
  Database,
  AlertTriangle,
  TriangleAlert,
  CircleCheck
} from "lucide-react";


function DashboardStats({ lakes = [] }) {

  const totalLakes = lakes.length;


  const criticalLakes = lakes.filter(
    (lake) => lake.risk_level === "CRITICAL"
  );


  const warningLakes = lakes.filter(
    (lake) => lake.risk_level === "WARNING"
  );


  const safeLakes = lakes.filter(
    (lake) => lake.risk_level === "SAFE"
  );


  const stats = [

    {
      label: "Lakes Monitored",
      value: totalLakes,
      icon: <Database size={26} />,
      type: "total",

      description:
        "Glacial lakes currently tracked by the Himalayan Shield AI monitoring system.",

      lakeList: lakes
    },


    {
      label: "Critical Risk",
      value: criticalLakes.length,
      icon: <AlertTriangle size={26} />,
      type: "critical",

      description:
        "Lakes showing severe risk indicators requiring priority monitoring.",

      lakeList: criticalLakes
    },


    {
      label: "Warning Level",
      value: warningLakes.length,
      icon: <TriangleAlert size={26} />,
      type: "warning",

      description:
        "Lakes showing unusual environmental conditions requiring observation.",

      lakeList: warningLakes
    },


    {
      label: "Safe Lakes",
      value: safeLakes.length,
      icon: <CircleCheck size={26} />,
      type: "safe",

      description:
        "Lakes currently showing relatively stable and low-risk conditions.",

      lakeList: safeLakes
    }

  ];


  return (

    <section className="dashboard-stats">

      {stats.map((stat) => (

        <div
          className={`stat-card ${stat.type}`}
          key={stat.label}
        >

          {/* MAIN STAT */}

          <div className="stat-main">

            <div className="stat-icon">
              {stat.icon}
            </div>


            <div className="stat-basic-info">

              <p>
                {stat.label}
              </p>

              <h2>
                {stat.value}
              </h2>

            </div>

          </div>


          {/* EXPANDED CONTENT */}

          <div className="stat-expanded">

            <p className="stat-description">
              {stat.description}
            </p>


            <div className="lake-list-title">

              <span>
                MONITORED LAKES
              </span>

              <strong>
                {stat.lakeList.length}
              </strong>

            </div>


            <div className="stat-lake-list">

              {stat.lakeList.length > 0 ? (

                stat.lakeList.map((lake) => (

                  <div
                    className="stat-lake-item"
                    key={lake.lake_id}
                  >

                    <div className="lake-item-left">

                      <span
                        className={`lake-status-dot ${(
                          lake.risk_level || "UNKNOWN"
                        ).toLowerCase()}`}
                      ></span>


                      <div>

                        <strong>
                          {lake.lake_name || lake.name || "Unknown Lake"}
                        </strong>


                        <small>
                          {lake.region || "Himalayan Region"}
                        </small>

                      </div>

                    </div>


                    <span className="lake-risk-score">

                      {lake.risk_score !== null &&
                      lake.risk_score !== undefined
                        ? `${Math.round(lake.risk_score)}%`
                        : "N/A"}

                    </span>

                  </div>

                ))

              ) : (

                <div className="no-lakes">
                  No lakes in this category
                </div>

              )}

            </div>

          </div>

        </div>

      ))}

    </section>

  );

}


export default DashboardStats;