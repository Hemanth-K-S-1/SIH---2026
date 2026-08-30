import { AlertTriangle, CheckCircle, Clock } from "lucide-react";

function AlertPanel({ lake }) {
const getAlertMessage = () => {
if (lake.risk_level === "CRITICAL") {
return {
title: "Critical Risk Alert",
message:
"Immediate monitoring is recommended. Multiple environmental indicators are currently elevated.",
action: "Escalate monitoring and notify disaster management authorities."
};
}

if (lake.risk_level === "WARNING") {
  return {
    title: "Warning Level Detected",
    message:
      "Environmental conditions require increased observation and periodic risk reassessment.",
    action: "Increase monitoring frequency and review recent environmental changes."
  };
}

return {
  title: "Conditions Stable",
  message:
    "Current environmental indicators remain within the expected monitoring range.",
  action: "Continue routine monitoring and scheduled reassessment."
};

};

const alert = getAlertMessage();

const getAlertClass = () => {
return lake.risk_level.toLowerCase();
};

return (
  <section className={`alert-panel ${getAlertClass()}`}>
    <div className="alert-main">
      <div className="alert-icon">
        {lake.risk_level === "SAFE" ? (
          <CheckCircle size={32} />
        ) : (
          <AlertTriangle size={32} />
        )}
      </div>

      <div>
        <h2>{alert.title}</h2>
        <p>{alert.message}</p>
      </div>
  </div>

  <div className="alert-details">
    <div>
      <span className="alert-label">Recommended Action</span>
      <strong>{alert.action}</strong>
    </div>

    <div className="last-updated">
      <Clock size={16} />
      <span>Last assessment: Just now</span>
    </div>
  </div>
</section>

);
}

export default AlertPanel;
