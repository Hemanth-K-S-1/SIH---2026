import { AlertTriangle, ShieldAlert } from "lucide-react";

function RiskFactors({ lake }) {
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

        <span className={`risk-badge ${lake.risk_level.toLowerCase()}`}>
          {lake.risk_level}
        </span>
      </div>

      <div className="factors-list">
        {lake.explanation.map((factor, index) => (
          <div className="factor-item" key={index}>
            <AlertTriangle size={20} />
            <span>{factor}</span>
          </div>
        ))}
  </div>

</section>

);
}

export default RiskFactors;
