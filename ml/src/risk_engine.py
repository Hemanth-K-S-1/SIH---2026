ALERT_THRESHOLD = 0.35


def get_risk_level(score):
    """
    Convert model probability into prototype risk level.

    IMPORTANT:
    These are prototype thresholds selected from
    model validation. They are NOT official
    disaster-warning thresholds.
    """

    if score < 0.15:
        return "SAFE"

    elif score < ALERT_THRESHOLD:
        return "WARNING"

    else:
        return "CRITICAL"


def get_risk_details(score):

    level = get_risk_level(score)

    if level == "SAFE":
        return {
            "risk_level": "SAFE",
            "color": "green",
            "message": "Low estimated GLOF susceptibility."
        }

    elif level == "WARNING":
        return {
            "risk_level": "WARNING",
            "color": "yellow",
            "message": "Moderate estimated GLOF susceptibility. Monitoring recommended."
        }

    else:
        return {
            "risk_level": "CRITICAL",
            "color": "red",
            "message": "High estimated GLOF susceptibility. Further assessment recommended."
        }