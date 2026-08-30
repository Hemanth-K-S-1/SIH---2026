import os
import sys
import joblib
import pandas as pd

sys.path.append(
    os.path.dirname(os.path.abspath(__file__))
)

from risk_engine import get_risk_level


# --------------------------------------------------
# Paths
# --------------------------------------------------

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

MEMBER2_PATH = os.path.join(
    BASE_DIR,
    "..",
    "data",
    "lakes_features.csv"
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
    "integrated_lake_risk.csv"
)


# --------------------------------------------------
# Load Person 2 data
# --------------------------------------------------

print("Loading Person 2 GIS/weather features...")

df = pd.read_csv(MEMBER2_PATH)

print("Person 2 lakes:", len(df))


# --------------------------------------------------
# Load your ML model
# --------------------------------------------------

print("Loading Member 1 ML model...")

model = joblib.load(MODEL_PATH)


# --------------------------------------------------
# IMPORTANT
# --------------------------------------------------
# The current Person 2 synthetic records do not contain
# all historical features required by the trained ML model.
#
# Therefore we do NOT fabricate missing ML features.
#
# For this integration demo, we preserve:
# 1. Person 2's GIS/environmental indicator
# 2. Person 2's environmental features
#
# The existing ML model remains the validated historical
# susceptibility model.
# --------------------------------------------------


output = df[
    [
        "lake_id",
        "lake_name",
        "region",
        "latitude",
        "longitude",
        "area_current_m2",
        "lake_area_change_pct",
        "elevation_m",
        "slope_deg",
        "distance_to_glacier_km",
        "rainfall_7d_mm",
        "rainfall_30d_mm",
        "temp_7d_c",
        "temp_30d_c",
        "demo_risk_score",
        "demo_risk_label",
        "data_mode"
    ]
].copy()


# --------------------------------------------------
# Create normalized environmental score
# --------------------------------------------------

output["environmental_risk_score"] = (
    output["demo_risk_score"]
)


# --------------------------------------------------
# Convert DEMO_RISK to dashboard level
# --------------------------------------------------

def convert_demo_label(label):

    if label == "LOW":
        return "SAFE"

    elif label == "MODERATE":
        return "WARNING"

    elif label in ["HIGH", "SEVERE"]:
        return "CRITICAL"

    return "UNKNOWN"


output["environmental_risk_level"] = (
    output["demo_risk_label"]
    .apply(convert_demo_label)
)


# --------------------------------------------------
# Final integration status
# --------------------------------------------------

output["ml_model_status"] = (
    "HISTORICAL_MODEL"
)

output["integration_note"] = (
    "Person 2 GIS/weather features are available. "
    "Current demo records are synthetic and do not contain "
    "the historical GLOF labels/features required to directly "
    "re-run the trained ML model."
)


# --------------------------------------------------
# Save
# --------------------------------------------------

output.to_csv(
    OUTPUT_PATH,
    index=False
)

print("\nIntegration file created successfully!")

print("Saved to:")
print(OUTPUT_PATH)

print("\nRisk distribution:")

print(
    output["environmental_risk_level"]
    .value_counts()
)

print("\nFirst 5 integrated records:")

print(
    output.head().to_string(index=False)
)
