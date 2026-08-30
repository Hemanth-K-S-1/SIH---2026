import os
import sys
import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.metrics import precision_score, recall_score, f1_score

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from preprocessing import load_data, prepare_features


# --------------------------------------------------
# Paths
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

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


# --------------------------------------------------
# Load data
# --------------------------------------------------

df = load_data(DATA_PATH)

X, y = prepare_features(df)


# --------------------------------------------------
# Same test split used during training
# --------------------------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)


# --------------------------------------------------
# Load trained model
# --------------------------------------------------

model = joblib.load(MODEL_PATH)


# --------------------------------------------------
# Get GLOF probabilities
# --------------------------------------------------

probabilities = model.predict_proba(X_test)[:, 1]


# --------------------------------------------------
# Test different thresholds
# --------------------------------------------------

print("\nTHRESHOLD ANALYSIS")
print("=" * 60)

best_threshold = 0.5
best_f1 = 0

for threshold in [
    0.05,
    0.10,
    0.15,
    0.20,
    0.25,
    0.30,
    0.35,
    0.40,
    0.45,
    0.50
]:

    predictions = (
        probabilities >= threshold
    ).astype(int)

    precision = precision_score(
        y_test,
        predictions,
        zero_division=0
    )

    recall = recall_score(
        y_test,
        predictions,
        zero_division=0
    )

    f1 = f1_score(
        y_test,
        predictions,
        zero_division=0
    )

    print(
        f"Threshold={threshold:.2f} | "
        f"Precision={precision:.3f} | "
        f"Recall={recall:.3f} | "
        f"F1={f1:.3f}"
    )

    if f1 > best_f1:
        best_f1 = f1
        best_threshold = threshold


# --------------------------------------------------
# Best threshold
# --------------------------------------------------

print("\n" + "=" * 60)

print(
    f"Best threshold based on F1: "
    f"{best_threshold:.2f}"
)

print(
    f"Best F1: "
    f"{best_f1:.3f}"
)