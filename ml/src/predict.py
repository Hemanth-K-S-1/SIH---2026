import os
import sys
import joblib
import pandas as pd

sys.path.append(
    os.path.dirname(os.path.abspath(__file__))
)

from preprocessing import engineer_features
from risk_engine import get_risk_details


BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

MODEL_PATH = os.path.join(
    BASE_DIR,
    "models",
    "glof_risk_model.pkl"
)


def load_model():
    """Load trained GLOF model."""
    return joblib.load(MODEL_PATH)


def predict_risk(lake_data):
    """
    Predict GLOF risk for raw lake data.

    lake_data can contain one or multiple lakes.
    """

    model = load_model()

    df = pd.DataFrame(lake_data)

    # Create engineered features
    df = engineer_features(df)

    # Model prediction
    probabilities = model.predict_proba(df)[:, 1]

    results = []

    for probability in probabilities:

        probability = float(probability)

        details = get_risk_details(
            probability
        )

        results.append({
            "risk_score": round(
                probability,
                4
            ),
            "risk_level": details[
                "risk_level"
            ],
            "message": details[
                "message"
            ]
        })

    return results


if __name__ == "__main__":

    # Test using one real lake
    example = {
        "Latitud": [35.795],
        "Longitd": [69.987],
        "Area": [0.023],
        "Altitud": [4511],
        "Dist_gr": [3],
        "Gr_fed": [90],

        "area1990": [0.0],
        "area2005": [0.023491],
        "area2018": [0.0],

        "mb_mean": [-0.143334],
        "mb_sd": [0.182138],
        "mb_median": [-0.1397],
        "mb_q25": [-0.268],
        "mb_q75": [-0.008825],

        "Type": ["M(o)"],
        "M_Basin": ["Amudarya"],
        "Basin": ["Surkhab"],
        "Sub_bsn": ["Surkhab"],
        "SmmrPrZ": ["dry"],
        "WtTmpZn": ["cold"],
        "region": ["Hindu Kush"]
    }

    result = predict_risk(example)

    print("\nGLOF RISK PREDICTION")
    print("====================")

    for item in result:
        print(
            f"Risk Score : {item['risk_score']}"
        )

        print(
            f"Risk Level : {item['risk_level']}"
        )

        print(
            f"Message    : {item['message']}"
        )