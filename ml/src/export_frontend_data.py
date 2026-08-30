import pandas as pd
import os


BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

INPUT_PATH = os.path.join(
    BASE_DIR,
    "data",
    "processed",
    "lake_risk_predictions.csv"
)

OUTPUT_PATH = os.path.join(
    BASE_DIR,
    "data",
    "processed",
    "frontend_lakes.json"
)


df = pd.read_csv(INPUT_PATH)


frontend_data = []

for _, row in df.iterrows():

    frontend_data.append({
        "lake_id": str(row["GLIMS_I"]),
        "latitude": float(row["Latitud"]),
        "longitude": float(row["Longitd"]),
        "area": float(row["Area"]),
        "elevation": float(row["Altitud"]),
        "glacier_distance": float(row["Dist_gr"]),
        "region": str(row["region"]),
        "risk_probability": float(row["risk_probability"]),
        "risk_score": float(row["risk_score"]),
        "risk_level": str(row["risk_level"])
    })


output = pd.DataFrame(frontend_data)

output.to_json(
    OUTPUT_PATH,
    orient="records",
    indent=2
)

print("Frontend JSON created successfully.")
print("Saved to:", OUTPUT_PATH)
print("Total lakes:", len(output))