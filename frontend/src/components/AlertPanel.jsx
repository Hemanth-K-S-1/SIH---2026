import {
  AlertTriangle,
  CheckCircle,
  Clock,
  ShieldAlert
} from "lucide-react";

function AlertPanel({ lake }) {

  if (!lake) return null;

  const riskLevel = lake.risk_level || "SAFE";


  const getAlertMessage = () => {

    if (riskLevel === "CRITICAL") {

      return {
        title: "Critical Risk Alert",

        message:
          lake.explanation ||
          "Multiple environmental indicators are elevated and require immediate attention.",

        action:
          "Escalate monitoring and notify disaster management authorities."
      };

    }


    if (riskLevel === "WARNING") {

      return {
        title: "Warning Level Detected",

        message:
          lake.explanation ||
          "Environmental conditions require increased observation and periodic risk reassessment.",

        action:
          "Increase monitoring frequency and review recent environmental changes."
      };

    }


    return {

      title: "Conditions Stable",

      message:
        lake.explanation ||
        "Current environmental indicators remain within the expected monitoring range.",

      action:
        "Continue routine monitoring and scheduled reassessment."

    };

  };


  const alert = getAlertMessage();


  const formatAssessmentDate = () => {

    if (!lake.observation_date) {
      return "Latest database assessment";
    }

    try {

      const date = new Date(lake.observation_date);

      return date.toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric"
      });

    } catch {

      return lake.observation_date;

    }

  };


  return (

    <section
      className={`alert-panel ${riskLevel.toLowerCase()}`}
    >

      <div className="alert-main">

        <div className="alert-icon">

          {riskLevel === "SAFE" ? (

            <CheckCircle size={32} />

          ) : (

            <AlertTriangle size={32} />

          )}

        </div>


        <div>

          <h2>
            {alert.title}
          </h2>

          <p>
            {alert.message}
          </p>

        </div>

      </div>


      <div className="alert-details">

        <div>

          <span className="alert-label">
            Recommended Action
          </span>

          <strong>
            {alert.action}
          </strong>

        </div>


        <div className="last-updated">

          <Clock size={16} />

          <span>
            Last assessment: {formatAssessmentDate()}
          </span>

        </div>

      </div>

    </section>

  );

}

export default AlertPanel;