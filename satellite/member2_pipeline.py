#!/usr/bin/env python3
"""
member2_pipeline.py
====================
Himalayan Shield AI (SIH1650 - GLOF Early Warning)
Member 2: Satellite / GIS module — main orchestrator.

This script builds a per-lake feature table for the Himalayan glacial-lake
GLOF early-warning system, in either:

    * SYNTHETIC / DEMO mode  (USE_REAL_DATA=False) — fully offline,
      reproducible, always runnable, clearly labelled as demo data.

    * REAL-DATA mode (USE_REAL_DATA=True) — pulls from local downloaded
      datasets (HMA/RGI lake inventory, Copernicus DEM, RGI/GLIMS glaciers,
      ERA5-Land weather) and/or Google Earth Engine for Sentinel-2, falling
      back to synthetic values field-by-field wherever a real source isn't
      available. This makes it safe to run on presentation day even with
      partial datasets.

Scientific framing (please keep this wording in anything user-facing):
    - Satellite observations are "near-real-time / latest available
      satellite observation", never claimed as continuous real-time data.
    - The system provides "AI-based GLOF risk estimation and early-warning
      decision support" — it does NOT predict the exact time of a GLOF.
    - The risk indicator computed here is a DEMO_RISK / GIS indicator for
      Member 1's ML model to consume — it is not the final AI prediction.

Outputs (fixed contract — do not rename):
    data/lakes_base.geojson
    data/lakes_features.csv
    data/lakes_for_frontend.geojson

Run:
    python -m satellite.member2_pipeline                # synthetic (default)
    python -m satellite.member2_pipeline --real          # attempt real data
    python -m satellite.member2_pipeline --synthetic     # force synthetic
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from . import config
from .gis_features import compute_area_change, compute_demo_risk_indicator, validate_records
from .satellite_data import DEMAdapter, GlacierAdapter, LakeInventoryAdapter, SentinelAdapter, SourceStatus
from .weather_data import ERA5Adapter


# ---------------------------------------------------------------------------
# Backward-compatible column order (original synthetic pipeline's columns
# first, then new real-data-capable additions appended after).
# ---------------------------------------------------------------------------
CSV_COLUMN_ORDER = [
    "lake_id",
    "lake_name",
    "region",
    "latitude",
    "longitude",
    "lake_area_m2",
    # --- new in the upgraded pipeline ---
    "observation_date",
    "previous_observation_date",
    "satellite_source",
    "area_current_m2",
    "area_previous_m2",
    "lake_area_change_m2",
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
    "data_mode",
]


def build_records(rng: random.Random) -> tuple[list[dict], SourceStatus]:
    """Runs all adapters for every lake and assembles the flat feature
    records that back all three output files."""
    status = SourceStatus()

    lake_inventory = LakeInventoryAdapter(status, rng)
    sentinel = SentinelAdapter(status, rng)
    dem = DEMAdapter(status, rng)
    glacier = GlacierAdapter(status, rng)
    weather = ERA5Adapter(status, rng)

    lakes = lake_inventory.load()
    print(f"  Loaded {len(lakes)} lakes  [{status.lake_inventory}]")

    records: list[dict] = []
    for lake in lakes:
        rec = dict(lake)

        area_obs = sentinel.get_area_observations(lake)
        rec.update(area_obs)
        rec.update(compute_area_change(area_obs["area_current_m2"], area_obs["area_previous_m2"]))

        # If the lake inventory already supplied elevation/glacier-distance
        # (canonical CSV -> Altitud / Dist_gr), pass them through so the DEM
        # and glacier adapters use them as-is instead of re-deriving or
        # overwriting with synthetic values.
        dem_vals = dem.get_elevation_slope(
            lake["latitude"], lake["longitude"], known_elevation_m=lake.get("elevation_m"),
        )
        rec.update(dem_vals)

        glacier_vals = glacier.get_distance_km(
            lake["latitude"], lake["longitude"], known_distance_km=lake.get("distance_to_glacier_km"),
        )
        rec.update(glacier_vals)

        weather_vals = weather.get_weather_features(lake)
        rec.update(weather_vals)

        risk = compute_demo_risk_indicator(rec)
        rec.update(risk)

        rec["data_mode"] = "REAL" if config.USE_REAL_DATA else "SYNTHETIC"

        records.append(rec)

    return records, status


# ---------------------------------------------------------------------------
# Output writers
# ---------------------------------------------------------------------------

def write_lakes_base_geojson(records: list[dict], path: Path) -> None:
    """Minimal base inventory GeoJSON — point geometry, core identity fields
    only. Kept simple/stable since other members may parse it directly."""
    features = []
    for r in records:
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [r["longitude"], r["latitude"]]},
            "properties": {
                "lake_id": r["lake_id"],
                "lake_name": r["lake_name"],
                "region": r["region"],
                "lake_area_m2": r["lake_area_m2"],
                "data_mode": r["data_mode"],
            },
        })
    fc = {
        "type": "FeatureCollection",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "generator": "Himalayan Shield AI - Member 2 Satellite/GIS pipeline",
        "features": features,
    }
    path.write_text(json.dumps(fc, indent=2), encoding="utf-8")


def write_lakes_features_csv(records: list[dict], path: Path) -> None:
    df = pd.DataFrame(records)
    # keep the fixed column order up front; anything extra (e.g. cloud_cover_pct,
    # weather_source, demo_risk_components) is appended after for transparency
    # without breaking anyone who reads columns by fixed position.
    ordered = [c for c in CSV_COLUMN_ORDER if c in df.columns]
    remaining = [c for c in df.columns if c not in ordered]
    df = df[ordered + remaining]
    df.to_csv(path, index=False)


def write_lakes_frontend_geojson(records: list[dict], path: Path) -> None:
    """Richer, frontend-ready GeoJSON: full feature set + human-readable
    risk label + the required scientific-framing disclaimer text baked in,
    so the frontend never has to invent its own copy for this."""
    features = []
    for r in records:
        props = {k: v for k, v in r.items() if k not in ("latitude", "longitude", "demo_risk_components")}
        props["risk_disclaimer"] = (
            "GIS risk indicator only (DEMO_RISK) — near-real-time / latest "
            "available satellite observation. Not a continuous real-time feed. "
            "Final AI-based GLOF risk estimation and early-warning decision "
            "support is produced by the ML model; this system does not "
            "predict the exact time of a GLOF event."
        )
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [r["longitude"], r["latitude"]]},
            "properties": props,
        })
    fc = {
        "type": "FeatureCollection",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "generator": "Himalayan Shield AI - Member 2 Satellite/GIS pipeline",
        "data_mode": "REAL" if config.USE_REAL_DATA else "SYNTHETIC",
        "features": features,
    }
    path.write_text(json.dumps(fc, indent=2), encoding="utf-8")


# ---------------------------------------------------------------------------
# QA report
# ---------------------------------------------------------------------------

def print_qa_report(records: list[dict], issues: dict, status: SourceStatus, dropped: int) -> None:
    df = pd.DataFrame(records)
    print("\n" + "=" * 70)
    print("QA REPORT — Member 2 Satellite/GIS Pipeline")
    print("=" * 70)
    print(f"Mode: {config.describe_mode()}")
    print("\nData sources used:")
    for k, v in status.as_dict().items():
        print(f"  - {k:24s}: {v}")

    print(f"\nNumber of lakes (clean / passed validation): {len(df)}")
    print(f"Records dropped during validation: {dropped}")
    print("Data quality issues detected:")
    for k, v in issues.items():
        print(f"  - {k:24s}: {v}")

    print("\nCanonical (Member 1 ML dataset) integration:")
    if status.canonical_used:
        valid_coords = int(df["latitude"].notna().sum()) if "latitude" in df.columns else 0
        print(f"  - canonical lake ID source  : {status.lake_inventory}")
        print(f"  - canonical IDs loaded      : {status.canonical_id_count}")
        print(f"  - duplicate GLIMS_I skipped : {status.canonical_duplicate_ids}")
        print(f"  - rows missing GLIMS_I      : {status.canonical_missing_id_rows}")
        print(f"  - valid coordinates (clean) : {valid_coords} / {len(df)}")
        non_syn = int((~df["lake_id"].astype(str).str.startswith("SYN_")).sum()) if "lake_id" in df.columns else 0
        print(f"  - lake_id values NOT SYN_*  : {non_syn} / {len(df)}  "
              "(should be all of them in canonical mode)")
    else:
        print("  - not used this run (synthetic mode or no glof_lakes.csv found)")

    if df.empty:
        print("\n[WARNING] No records survived validation — nothing to report.")
        print("=" * 70 + "\n")
        return

    print(f"\nSatellite observations: {df['observation_date'].nunique()} distinct dates "
          f"(latest: {df['observation_date'].max()})")

    def stats_block(title: str, col: str, unit: str = ""):
        s = df[col]
        print(f"\n{title}:")
        print(f"  min={s.min():.2f}{unit}  max={s.max():.2f}{unit}  "
              f"mean={s.mean():.2f}{unit}  median={s.median():.2f}{unit}")

    stats_block("Lake area (current, m^2)", "area_current_m2")
    stats_block("Lake area change (%)", "lake_area_change_pct", "%")
    stats_block("Elevation (m)", "elevation_m")
    stats_block("Slope (deg)", "slope_deg")
    stats_block("Distance to glacier (km)", "distance_to_glacier_km")
    stats_block("Rainfall 30d (mm)", "rainfall_30d_mm")
    stats_block("Temperature 30d (C)", "temp_30d_c")

    print("\nMissing values per column:")
    missing = df.isna().sum()
    missing = missing[missing > 0]
    if missing.empty:
        print("  none")
    else:
        for col, n in missing.items():
            print(f"  - {col}: {n}")

    print("\nDEMO risk distribution:")
    print(df["demo_risk_label"].value_counts().to_string())
    print(
        "\nNOTE: demo_risk_score/label are explainable GIS indicators for "
        "Member 1's ML model to consume, NOT the final AI prediction."
    )
    print("=" * 70 + "\n")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Himalayan Shield AI - Member 2 Satellite/GIS pipeline")
    parser.add_argument("--real", action="store_true", help="Force real-data mode for this run")
    parser.add_argument("--synthetic", action="store_true", help="Force synthetic/demo mode for this run")
    parser.add_argument("--seed", type=int, default=config.SYNTHETIC_RANDOM_SEED,
                         help="Random seed for synthetic generation (default: %(default)s)")
    args = parser.parse_args(argv)

    if args.real and args.synthetic:
        parser.error("--real and --synthetic are mutually exclusive")
    if args.real:
        config.USE_REAL_DATA = True
    if args.synthetic:
        config.USE_REAL_DATA = False

    config.ensure_directories()

    print("Himalayan Shield AI - Member 2 Satellite/GIS Pipeline")
    print(f"Mode: {config.describe_mode()}\n")

    rng = random.Random(args.seed)

    records, status = build_records(rng)
    clean_records, issues = validate_records(records)
    dropped = len(records) - len(clean_records)

    if not clean_records:
        print("[ERROR] All records were dropped during validation. "
              "Check data sources / study-area bounding box in config.py.")
        return 1

    write_lakes_base_geojson(clean_records, config.OUTPUT_LAKES_BASE_GEOJSON)
    write_lakes_features_csv(clean_records, config.OUTPUT_LAKES_FEATURES_CSV)
    write_lakes_frontend_geojson(clean_records, config.OUTPUT_LAKES_FRONTEND_GEOJSON)

    print("Output files written:")
    print(f"  - {config.OUTPUT_LAKES_BASE_GEOJSON}")
    print(f"  - {config.OUTPUT_LAKES_FEATURES_CSV}")
    print(f"  - {config.OUTPUT_LAKES_FRONTEND_GEOJSON}")

    print_qa_report(clean_records, issues, status, dropped)

    return 0


if __name__ == "__main__":
    sys.exit(main())
