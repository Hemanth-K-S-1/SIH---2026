import os
import sys
import joblib
import pandas as pd

sys.path.append(
    os.path.dirname(os.path.abspath(__file__))
)

from preprocessing import load_data, engineer_features
from risk_engine import get_risk_level


# --------------------------------------------------
# Paths
# --------------------------------------------------

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

DATA_PATH = os.path.join(
    BASE_DIR,
    "data",
    "raw",
    "glof_lakes.csv"
)

MODEL_PATH = os.path.join(
    BASE_DIR,
    "models",
    "glof_risk_model.pkl"
)

OUTPUT_PATH = os.path.join(
    BASE_DIR,
    "data",
    "processed",
    "lake_risk_predictions.csv"
)


# --------------------------------------------------
# Load
# --------------------------------------------------

print("Loading lake dataset...")

df = load_data(DATA_PATH)

print("Total lakes:", len(df))


# --------------------------------------------------
# Feature engineering
# --------------------------------------------------

df_features = engineer_features(df)


# --------------------------------------------------
# Load model
# --------------------------------------------------

print("Loading trained model...")

model = joblib.load(MODEL_PATH)


# --------------------------------------------------
# Predict
# --------------------------------------------------

print("Generating predictions...")

probabilities = model.predict_proba(
    df_features
)[:, 1]


# --------------------------------------------------
# Add results
# --------------------------------------------------

df["risk_probability"] = probabilities

df["risk_score"] = (
    probabilities * 100
).round(2)

df["risk_level"] = [
    get_risk_level(float(p))
    for p in probabilities
]


# --------------------------------------------------
# Select useful columns for frontend
# --------------------------------------------------

output_columns = [
    "ID",
    "GLIMS_I",
    "Latitud",
    "Longitd",
    "Area",
    "Altitud",
    "Dist_gr",
    "Gr_fed",
    "region",
    "risk_probability",
    "risk_score",
    "risk_level"
]

output = df[output_columns]


# --------------------------------------------------
# Save
# --------------------------------------------------

output.to_csv(
    OUTPUT_PATH,
    index=False
)

print("\nPrediction file created successfully!")

print(
    "Saved to:",
    OUTPUT_PATH
)

print("\nRisk distribution:")

print(
    output["risk_level"].value_counts()
)

print("\nFirst 10 predictions:")

print(
    output.head(10).to_string(index=False)
)