import os
import pandas as pd
import numpy as np


BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

INPUT = os.path.join(
    BASE_DIR,
    "data",
    "raw",
    "glof_lakes.csv"
)

OUTPUT = os.path.join(
    BASE_DIR,
    "data",
    "processed",
    "project_40_lakes.csv"
)


df = pd.read_csv(INPUT)

# ---------------------------------------------------------
# 1. Select ALL historical GLOF-positive lakes
# ---------------------------------------------------------

glof_lakes = df[df["GLOF"] == 1].copy()

print("Historical GLOF lakes:", len(glof_lakes))


# ---------------------------------------------------------
# 2. Select 10 representative non-GLOF lakes
#
# We prefer lakes with:
# - large area
# - high elevation
# - glacier-fed status
# - relatively close glacier distance
# ---------------------------------------------------------

non_glof = df[df["GLOF"] == 0].copy()

# Normalize useful environmental indicators
def normalize(series):
    minimum = series.min()
    maximum = series.max()

    if maximum == minimum:
        return pd.Series(0.0, index=series.index)

    return (series - minimum) / (maximum - minimum)


non_glof["selection_score"] = (
    0.30 * normalize(non_glof["Area"])
    + 0.25 * normalize(non_glof["Altitud"])
    + 0.25 * normalize(non_glof["Gr_fed"])
    + 0.20 * (1 - normalize(non_glof["Dist_gr"]))
)


# Select high-susceptibility representatives
comparison_lakes = (
    non_glof
    .sort_values("selection_score", ascending=False)
    .head(10)
    .copy()
)


# ---------------------------------------------------------
# 3. Combine
# ---------------------------------------------------------

project_lakes = pd.concat(
    [glof_lakes, comparison_lakes],
    ignore_index=True
)


# ---------------------------------------------------------
# 4. Add project IDs
# ---------------------------------------------------------

project_lakes.insert(
    0,
    "project_id",
    [
        f"PROJECT_{i:03d}"
        for i in range(1, len(project_lakes) + 1)
    ]
)


# ---------------------------------------------------------
# 5. Save
# ---------------------------------------------------------

os.makedirs(
    os.path.dirname(OUTPUT),
    exist_ok=True
)

project_lakes.to_csv(
    OUTPUT,
    index=False
)


# ---------------------------------------------------------
# Report
# ---------------------------------------------------------

print("\n" + "=" * 60)
print("PROJECT LAKE SELECTION")
print("=" * 60)

print("Total selected:", len(project_lakes))
print("Historical GLOF:", (project_lakes["GLOF"] == 1).sum())
print("Non-GLOF:", (project_lakes["GLOF"] == 0).sum())

print("\nBy region:")
print(
    project_lakes
    .groupby("region")["GLOF"]
    .agg(["count", "sum"])
    .sort_values("sum", ascending=False)
)

print("\nSaved to:")
print(OUTPUT)

print("\nSelected lakes:")
print(
    project_lakes[
        [
            "project_id",
            "ID",
            "GLIMS_I",
            "Latitud",
            "Longitd",
            "Area",
            "Altitud",
            "Dist_gr",
            "Gr_fed",
            "GLOF",
            "region"
        ]
    ].to_string(index=False)
)