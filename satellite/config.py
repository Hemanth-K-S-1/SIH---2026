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
# The team's canonical inventory (Member 1's ML dataset). Checked FIRST in
# real mode, ahead of the generic HMA/RGI-style candidates below, because it
# is the shared source of truth for lake_id across the whole team.
CANONICAL_LAKES_CSV_NAME = "glof_lakes.csv"

LAKE_INVENTORY_CANDIDATES = [
    "hma_glacial_lakes.geojson",
    "himalaya_lakes.geojson",
    "glacial_lake_inventory.geojson",
    "lakes.geojson",
    "lakes.shp",
]

# Column names in the canonical team CSV (ml/data/raw/glof_lakes.csv, mirrored
# locally at data/raw/lakes/glof_lakes.csv) and how they map onto Member 2's
# internal schema. GLIMS_I is the team-wide join key -> lake_id.
CANONICAL_COLUMN_MAP = {
    "GLIMS_I": "lake_id",
    "Latitud": "latitude",
    "Longitd": "longitude",
    "Area": "lake_area_m2",
    "Altitud": "elevation_m",
    "Dist_gr": "distance_to_glacier_km",
    "region": "region",
}

# RGI/GLIMS-style "Area" attributes are conventionally recorded in km^2, not
# m^2. Since Member 2's internal schema is in m^2 (lake_area_m2), the
# canonical loader converts using this flag. Set to False (or override with
# env var CANONICAL_AREA_UNIT=m2) if your copy of glof_lakes.csv already has
# Area in m^2.
CANONICAL_AREA_IS_KM2 = os.environ.get("CANONICAL_AREA_UNIT", "km2").strip().lower() != "m2"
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
# 3. STUDY AREA (used to bound SYNTHETIC generation only, and to optionally
#    flag/filter real data — NOT to silently discard real canonical lakes)
# ---------------------------------------------------------------------------
# Rough bounding box covering the Indian Himalaya / high-mountain-Asia belt
# relevant to GLOF risk (Himachal Pradesh, Uttarakhand, Sikkim, Nepal border
# tracts). This is used to keep SYNTHETIC points geographically plausible.
#
# IMPORTANT: Member 1's canonical dataset (ml/data/raw/glof_lakes.csv) also
# includes Hindu Kush lakes (e.g. lat ~35.x, lon ~69-71.x), which sit outside
# this box. Real/canonical data is therefore NEVER dropped just for falling
# outside STUDY_AREA_BBOX — see GEO_FILTER_MODE below.
STUDY_AREA_BBOX = {
    "min_lat": 27.0,
    "max_lat": 35.5,
    "min_lon": 76.0,
    "max_lon": 89.0,
}

# A wider bounding box covering the full High-Mountain-Asia / Hindu Kush -
# Himalaya - Karakoram belt. Used as the hard sanity-check range for REAL
# and CANONICAL data (catches genuinely broken coordinates — e.g. lat/lon
# swapped, or a row from a totally different continent — without rejecting
# legitimate Hindu Kush or Karakoram lakes).
HMA_BBOX = {
    "min_lat": 25.0,
    "max_lat": 40.0,
    "min_lon": 60.0,
    "max_lon": 100.0,
}

# How geographic scope is enforced. This is intentionally configurable
# rather than a single hardcoded bbox check:
#   "flag_only"   -> never drop for geography, only flag out-of-STUDY_AREA_BBOX
#                    records in the QA report (default; safest for canonical data)
#   "hma_strict"  -> drop records outside HMA_BBOX (catches clearly broken
#                    coordinates); still keeps Hindu Kush / Karakoram lakes
#   "study_area"  -> drop records outside STUDY_AREA_BBOX (legacy behaviour;
#                    intended for SYNTHETIC-only runs, not recommended for
#                    real/canonical data since it would discard valid lakes)
GEO_FILTER_MODE = os.environ.get("GEO_FILTER_MODE", "flag_only").strip().lower()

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
