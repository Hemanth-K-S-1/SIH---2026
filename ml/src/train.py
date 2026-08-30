import os
import sys
import joblib

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_auc_score,
    average_precision_score
)

# Allow importing preprocessing.py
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

MODEL_DIR = os.path.join(
    BASE_DIR,
    "models"
)

MODEL_PATH = os.path.join(
    MODEL_DIR,
    "glof_risk_model.pkl"
)


# --------------------------------------------------
# Load data
# --------------------------------------------------

print("\nLoading dataset...")

df = load_data(DATA_PATH)

print("Dataset shape:", df.shape)

X, y = prepare_features(df)

print("Number of features:", X.shape[1])
print("\nTarget distribution:")
print(y.value_counts())


# --------------------------------------------------
# Identify feature types
# --------------------------------------------------

numeric_features = [
    "Latitud",
    "Longitd",
    "Area",
    "Altitud",
    "Dist_gr",
    "Gr_fed",
    "area1990",
    "area2005",
    "area2018",
    "mb_mean",
    "mb_sd",
    "mb_median",
    "mb_q25",
    "mb_q75",
    "area_change_1990_2018",
    "area_change_2005_2018",
    "growth_1990_2018",
    "growth_2005_2018",
]

categorical_features = [
    "Type",
    "M_Basin",
    "Basin",
    "Sub_bsn",
    "SmmrPrZ",
    "WtTmpZn",
    "region",
]


# --------------------------------------------------
# Numeric preprocessing
# --------------------------------------------------

numeric_pipeline = Pipeline(
    steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ]
)


# --------------------------------------------------
# Categorical preprocessing
# --------------------------------------------------

categorical_pipeline = Pipeline(
    steps=[
        ("imputer", SimpleImputer(strategy="most_frequent")),
        (
            "onehot",
            OneHotEncoder(
                handle_unknown="ignore"
            )
        )
    ]
)


# --------------------------------------------------
# Combine preprocessing
# --------------------------------------------------

preprocessor = ColumnTransformer(
    transformers=[
        ("numeric", numeric_pipeline, numeric_features),
        ("categorical", categorical_pipeline, categorical_features)
    ]
)


# --------------------------------------------------
# Train/Test split
# --------------------------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

print("\nTraining samples:", len(X_train))
print("Testing samples:", len(X_test))

print("\nTraining target distribution:")
print(y_train.value_counts())

print("\nTesting target distribution:")
print(y_test.value_counts())


# --------------------------------------------------
# Random Forest
# --------------------------------------------------

model = RandomForestClassifier(
    n_estimators=500,
    max_depth=12,
    min_samples_leaf=2,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1
)


# --------------------------------------------------
# Complete pipeline
# --------------------------------------------------

pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        ("model", model)
    ]
)


# --------------------------------------------------
# Train
# --------------------------------------------------

print("\nTraining Random Forest...")

pipeline.fit(X_train, y_train)

print("Training completed.")


# --------------------------------------------------
# Predictions
# --------------------------------------------------

y_pred = pipeline.predict(X_test)

y_probability = pipeline.predict_proba(X_test)[:, 1]


# --------------------------------------------------
# Evaluation
# --------------------------------------------------

print("\n==============================")
print("MODEL EVALUATION")
print("==============================")

print("\nClassification Report:")
print(
    classification_report(
        y_test,
        y_pred,
        zero_division=0
    )
)

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred))


# ROC-AUC
roc_auc = roc_auc_score(
    y_test,
    y_probability
)

# PR-AUC
pr_auc = average_precision_score(
    y_test,
    y_probability
)

print("\nROC-AUC:", round(roc_auc, 4))
print("PR-AUC:", round(pr_auc, 4))


# --------------------------------------------------
# Save model
# --------------------------------------------------

os.makedirs(MODEL_DIR, exist_ok=True)

joblib.dump(
    pipeline,
    MODEL_PATH
)

print("\nModel saved successfully:")
print(MODEL_PATH)