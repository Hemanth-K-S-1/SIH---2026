import { AlertTriangle, ShieldAlert, CheckCircle } from "lucide-react";

function RiskFactors({ lake }) {

  if (!lake) return null;


  // Normalize explanation from backend
  let factors = [];

  if (Array.isArray(lake.explanation)) {
    factors = lake.explanation;
  } else if (typeof lake.explanation === "string") {
    // Split explanation into readable points if possible
    factors = lake.explanation
      .split(/[.;]/)
      .map((item) => item.trim())
      .filter(Boolean);
  }


  // Fallback explanation if backend explanation is unavailable
  if (factors.length === 0) {

    factors = [];

    if (
      lake.lake_area_change_pct !== null &&
      lake.lake_area_change_pct !== undefined
    ) {
      factors.push(
        `Lake surface area changed by ${lake.lake_area_change_pct}%`
      );
    }

    if (
      lake.rainfall_30d_mm !== null &&
      lake.rainfall_30d_mm !== undefined
    ) {
      factors.push(
        `30-day accumulated rainfall: ${lake.rainfall_30d_mm} mm`
      );
    }

    if (
      lake.temp_30d_c !== null &&
      lake.temp_30d_c !== undefined
    ) {
      factors.push(
        `30-day average temperature: ${lake.temp_30d_c}°C`
      );
    }

    if (
      lake.slope_deg !== null &&
      lake.slope_deg !== undefined
    ) {
      factors.push(
        `Surrounding terrain slope: ${lake.slope_deg}°`
      );
    }

    if (
      lake.distance_to_glacier_km !== null &&
      lake.distance_to_glacier_km !== undefined
    ) {
      factors.push(
        `Distance to glacier: ${lake.distance_to_glacier_km} km`
      );
    }

  }


  const riskLevel = lake.risk_level || "SAFE";


  return (

    <section className="risk-factors-section">

      <div className="risk-factors-header">

        <div>

          <h2>
            <ShieldAlert size={22} />
            AI Risk Explanation
          </h2>

          <p>
            Key environmental factors influencing the current risk assessment
          </p>

        </div>


        <span
          className={`risk-badge ${riskLevel.toLowerCase()}`}
        >
          {riskLevel}
        </span>

      </div>


      <div className="factors-list">

        {factors.length > 0 ? (

          factors.map((factor, index) => (

            <div
              className="factor-item"
              key={index}
            >

              <AlertTriangle size={20} />

              <span>
                {factor}
              </span>

            </div>

          ))

        ) : (

          <div className="factor-item">

            <CheckCircle size={20} />

            <span>
              No significant risk factors detected in the latest observation.
            </span>

          </div>

        )}

      </div>

    </section>

  );

}

export default RiskFactors;