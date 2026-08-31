import pandas as pd
import numpy as np


TARGET = "GLOF"


NUMERIC_FEATURES = [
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


CATEGORICAL_FEATURES = [
    "Type",
    "M_Basin",
    "Basin",
    "Sub_bsn",
    "SmmrPrZ",
    "WtTmpZn",
    "region",
]


FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def load_data(path):
    """Load raw GLOF dataset."""
    return pd.read_csv(path)


def engineer_features(df):
    """
    Create derived features from the raw lake dataset.
    """

    df = df.copy()

    # Lake area change
    df["area_change_1990_2018"] = (
        df["area2018"] - df["area1990"]
    )

    df["area_change_2005_2018"] = (
        df["area2018"] - df["area2005"]
    )

    # Relative growth
    df["growth_1990_2018"] = (
        (df["area2018"] - df["area1990"])
        / df["area1990"].replace(0, np.nan)
    )

    df["growth_2005_2018"] = (
        (df["area2018"] - df["area2005"])
        / df["area2005"].replace(0, np.nan)
    )

    # Replace infinite values
    df = df.replace(
        [np.inf, -np.inf],
        np.nan
    )

    return df


def prepare_features(df):
    """
    Convert raw lake data into ML features.
    """

    df = engineer_features(df)

    X = df[FEATURES]

    y = None

    if TARGET in df.columns:
        y = df[TARGET].astype(int)

    return X, y