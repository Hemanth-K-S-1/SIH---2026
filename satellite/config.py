"""
config.py
=========
Central configuration for the Himalayan Shield AI - Member 2 (Satellite/GIS)
pipeline.

This is the ONLY file most teammates should need to edit to switch between
synthetic demo mode and real-data mode, or to point at a different data
folder.

Nothing in here talks to the network or to disk on import — it only builds
paths and constants — so importing config.py is always safe/fast.
"""

from __future__ import annotations

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. MASTER SWITCH
# ---------------------------------------------------------------------------
# True  -> pipeline attempts to use real data sources (local files first,
#          Google Earth Engine second) and only falls back to synthetic
#          values for whichever pieces are unavailable.
# False -> pipeline generates fully synthetic DEMO data end-to-end
#          (this is the original, always-runnable behaviour).
#
# Can be overridden without editing code:
#   Windows (PowerShell):  $env:USE_REAL_DATA="true"
#   Windows (cmd):         set USE_REAL_DATA=true
#   Linux/Mac:             export USE_REAL_DATA=true
USE_REAL_DATA: bool = os.environ.get("USE_REAL_DATA", "False").strip().lower() in (
    "1", "true", "yes", "on",
)

# If True, the pipeline will attempt to import and authenticate the Google
# Earth Engine adapter for Sentinel-2 imagery when USE_REAL_DATA is True and
# no usable local satellite file is found. If GEE isn't installed/authed,
# the pipeline automatically falls back to local files, then synthetic.
ENABLE_GEE: bool = os.environ.get("ENABLE_GEE", "True").strip().lower() in (
    "1", "true", "yes", "on",
)

# ---------------------------------------------------------------------------
# 2. PATHS
# ---------------------------------------------------------------------------
# Project root = parent of the "satellite" package directory.
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"

RAW_LAKES_DIR: Path = RAW_DATA_DIR / "lakes"
RAW_DEM_DIR: Path = RAW_DATA_DIR / "dem"
RAW_GLACIERS_DIR: Path = RAW_DATA_DIR / "glaciers"
RAW_WEATHER_DIR: Path = RAW_DATA_DIR / "weather"

DOCS_DIR: Path = PROJECT_ROOT / "docs"

# --- OUTPUT CONTRACT (do not rename — Members 1/3/4 depend on these) -------
OUTPUT_LAKES_BASE_GEOJSON: Path = DATA_DIR / "lakes_base.geojson"
OUTPUT_LAKES_FEATURES_CSV: Path = DATA_DIR / "lakes_features.csv"
OUTPUT_LAKES_FRONTEND_GEOJSON: Path = DATA_DIR / "lakes_for_frontend.geojson"

# Well-known candidate filenames the pipeline will look for in "real data"
# mode before deciding a source is unavailable. Any of these being present
# is enough; teams do not need every one.
LAKE_INVENTORY_CANDIDATES = [
    "hma_glacial_lakes.geojson",
    "himalaya_lakes.geojson",
    "glacial_lake_inventory.geojson",
    "lakes.geojson",
    "lakes.shp",
]
DEM_CANDIDATES = [
    "copernicus_dem.tif",
    "copdem_glo30.tif",
    "dem.tif",
]
GLACIER_CANDIDATES = [
    "rgi_himalaya.shp",
    "rgi_himalaya.geojson",
    "glims_himalaya.geojson",
    "glaciers.geojson",
    "glaciers.shp",
]
WEATHER_CANDIDATES = [
    "era5_land.nc",
    "era5_land.csv",
    "weather.csv",
]

# ---------------------------------------------------------------------------
# 3. STUDY AREA (used to bound synthetic generation + sanity-check real data)
# ---------------------------------------------------------------------------
# Rough bounding box covering the Indian Himalaya / high-mountain-Asia belt
# relevant to GLOF risk (Himachal Pradesh, Uttarakhand, Sikkim, Nepal border
# tracts). Real data outside this box is still accepted; it's only used to
# keep synthetic points geographically plausible.
STUDY_AREA_BBOX = {
    "min_lat": 27.0,
    "max_lat": 35.5,
    "min_lon": 76.0,
    "max_lon": 89.0,
}

REGIONS = [
    "Himachal Pradesh",
    "Uttarakhand",
    "Sikkim",
    "Arunachal Pradesh",
    "Nepal Border Tract",
    "Ladakh",
]

# ---------------------------------------------------------------------------
# 4. SYNTHETIC-MODE TUNING
# ---------------------------------------------------------------------------
SYNTHETIC_MIN_LAKES = 20
SYNTHETIC_MAX_LAKES = 40
SYNTHETIC_RANDOM_SEED = 42  # fixed for reproducible demo runs

SYNTHETIC_ELEVATION_RANGE_M = (3200, 5800)
SYNTHETIC_SLOPE_RANGE_DEG = (2, 45)
SYNTHETIC_GLACIER_DIST_RANGE_KM = (0.1, 15.0)
SYNTHETIC_LAKE_AREA_RANGE_M2 = (5_000, 900_000)
SYNTHETIC_AREA_CHANGE_PCT_RANGE = (-5.0, 35.0)  # lakes tend to grow, occasionally shrink
SYNTHETIC_RAINFALL_7D_RANGE_MM = (0, 180)
SYNTHETIC_RAINFALL_30D_RANGE_MM = (10, 420)
SYNTHETIC_TEMP_7D_RANGE_C = (-5, 18)
SYNTHETIC_TEMP_30D_RANGE_C = (-8, 16)

# ---------------------------------------------------------------------------
# 5. DATA-QUALITY THRESHOLDS
# ---------------------------------------------------------------------------
MIN_PLAUSIBLE_LAKE_AREA_M2 = 100          # anything smaller is likely noise
MAX_PLAUSIBLE_LAKE_AREA_M2 = 50_000_000   # ~50 sq km ceiling sanity check
MIN_PLAUSIBLE_ELEVATION_M = 500
MAX_PLAUSIBLE_ELEVATION_M = 9000

# ---------------------------------------------------------------------------
# 6. RISK INDICATOR (rule-based, explainable — NOT the final ML prediction)
# ---------------------------------------------------------------------------
# These weights produce an interpretable 0-100 GIS risk indicator that
# Member 1's ML model can use as ONE input feature among others. This is
# explicitly NOT the production GLOF risk prediction.
RISK_WEIGHTS = {
    "area_change_pct": 0.35,   # rapid lake growth is a classic GLOF precursor
    "slope_deg": 0.20,         # steeper downstream slope -> faster/worse flow
    "glacier_proximity": 0.20, # closer to glacier -> higher hazard exposure
    "rainfall_30d": 0.15,      # heavy recent precipitation raises lake level
    "temp_30d": 0.10,          # warmer periods accelerate glacial melt
}

RISK_BINS = [
    (0, 25, "LOW"),
    (25, 50, "MODERATE"),
    (50, 75, "HIGH"),
    (75, 101, "SEVERE"),
]


def ensure_directories() -> None:
    """Create the expected folder layout if it doesn't already exist.

    Safe to call multiple times. Does not touch existing files.
    """
    for d in (
        DATA_DIR, RAW_DATA_DIR, RAW_LAKES_DIR, RAW_DEM_DIR,
        RAW_GLACIERS_DIR, RAW_WEATHER_DIR, DOCS_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)


def describe_mode() -> str:
    """Human-readable one-liner the pipeline prints at startup."""
    if USE_REAL_DATA:
        gee = "GEE optional-enabled" if ENABLE_GEE else "GEE disabled"
        return f"REAL-DATA mode (local files first, {gee}, synthetic fallback per-field)"
    return "SYNTHETIC / DEMO mode (offline, fully reproducible)"
