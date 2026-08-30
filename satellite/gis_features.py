"""
gis_features.py
================
Feature engineering, explainable GIS risk indicators, and data-quality
validation shared by the pipeline.

Nothing here touches disk or the network — it's pure transformation logic
over already-fetched values, which makes it trivially unit-testable and
reusable regardless of whether the upstream data was real or synthetic.
"""

from __future__ import annotations

from . import config


# ---------------------------------------------------------------------------
# Feature engineering
# ---------------------------------------------------------------------------

def compute_area_change(area_current_m2: float, area_previous_m2: float) -> dict:
    """Absolute and percentage change in lake surface area between the two
    most recent usable satellite observations."""
    change_m2 = area_current_m2 - area_previous_m2
    if area_previous_m2 > 0:
        change_pct = (change_m2 / area_previous_m2) * 100.0
    else:
        change_pct = 0.0
    return {
        "lake_area_change_m2": round(change_m2, 1),
        "lake_area_change_pct": round(change_pct, 2),
    }


def _normalize(value: float, lo: float, hi: float, invert: bool = False) -> float:
    """Clamp+scale a value into 0-100. If invert=True, smaller raw values
    score higher (used for glacier distance, where *closer* = more hazard)."""
    if hi == lo:
        return 50.0
    v = max(lo, min(hi, value))
    score = (v - lo) / (hi - lo) * 100.0
    return 100.0 - score if invert else score


def compute_demo_risk_indicator(record: dict) -> dict:
    """Rule-based, fully explainable 0-100 GIS risk indicator.

    IMPORTANT — scope boundary:
    This is a transparent, weighted combination of GIS/remote-sensing
    features. It is a DEMO_RISK indicator meant to feed Member 1's ML model
    as one candidate input feature (or to power an offline demo when the ML
    service isn't available). It is explicitly NOT the system's final GLOF
    prediction, which is owned by Member 1's ML pipeline.
    """
    w = config.RISK_WEIGHTS

    area_change_score = _normalize(record.get("lake_area_change_pct", 0.0), -10, 40)
    slope_score = _normalize(record.get("slope_deg", 0.0), 0, 45)
    glacier_score = _normalize(record.get("distance_to_glacier_km", 10.0), 0, 15, invert=True)
    rainfall_score = _normalize(record.get("rainfall_30d_mm", 0.0), 0, 400)
    temp_score = _normalize(record.get("temp_30d_c", 0.0), -8, 16)

    weighted = (
        area_change_score * w["area_change_pct"]
        + slope_score * w["slope_deg"]
        + glacier_score * w["glacier_proximity"]
        + rainfall_score * w["rainfall_30d"]
        + temp_score * w["temp_30d"]
    )
    weighted = round(min(100.0, max(0.0, weighted)), 2)

    label = "UNKNOWN"
    for lo, hi, name in config.RISK_BINS:
        if lo <= weighted < hi:
            label = name
            break

    return {
        "demo_risk_score": weighted,
        "demo_risk_label": label,
        "demo_risk_components": {
            "area_change_contribution": round(area_change_score * w["area_change_pct"], 2),
            "slope_contribution": round(slope_score * w["slope_deg"], 2),
            "glacier_proximity_contribution": round(glacier_score * w["glacier_proximity"], 2),
            "rainfall_contribution": round(rainfall_score * w["rainfall_30d"], 2),
            "temperature_contribution": round(temp_score * w["temp_30d"], 2),
        },
        "risk_disclaimer": (
            "DEMO_RISK: explainable GIS rule-based indicator for demo/offline "
            "use only. Final production GLOF risk prediction is produced by "
            "Member 1's ML model, which may consume this indicator as one of "
            "several input features."
        ),
    }


# ---------------------------------------------------------------------------
# Data-quality validation
# ---------------------------------------------------------------------------

def validate_records(records: list[dict]) -> tuple[list[dict], dict]:
    """Filters out unusable records and returns (clean_records, qa_issues).

    qa_issues keys: invalid_geometry, missing_coordinates, impossible_area,
    invalid_crs_flagged, missing_feature_values, duplicate_ids
    """
    issues = {
        "invalid_geometry": 0,
        "missing_coordinates": 0,
        "impossible_area": 0,
        "invalid_crs_flagged": 0,
        "missing_feature_values": 0,
        "duplicate_ids": 0,
    }

    seen_ids: set[str] = set()
    clean: list[dict] = []

    for rec in records:
        lake_id = rec.get("lake_id")

        if lake_id in seen_ids:
            issues["duplicate_ids"] += 1
            continue
        seen_ids.add(lake_id)

        lat, lon = rec.get("latitude"), rec.get("longitude")
        if lat is None or lon is None:
            issues["missing_coordinates"] += 1
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            issues["invalid_geometry"] += 1
            continue

        # Geographic scope check — behaviour depends on config.GEO_FILTER_MODE
        # (see config.py for the full rationale). Real/canonical data must
        # never be silently discarded just for sitting outside the narrow
        # synthetic-mode study area (e.g. Hindu Kush lakes in Member 1's
        # canonical dataset), so the default mode only flags, never drops.
        mode = config.GEO_FILTER_MODE
        if mode == "study_area":
            bbox = config.STUDY_AREA_BBOX
            margin = 3.0
            in_bounds = (bbox["min_lat"] - margin <= lat <= bbox["max_lat"] + margin
                         and bbox["min_lon"] - margin <= lon <= bbox["max_lon"] + margin)
            if not in_bounds:
                issues["invalid_crs_flagged"] += 1
                continue
        elif mode == "hma_strict":
            bbox = config.HMA_BBOX
            in_bounds = (bbox["min_lat"] <= lat <= bbox["max_lat"]
                         and bbox["min_lon"] <= lon <= bbox["max_lon"])
            if not in_bounds:
                issues["invalid_crs_flagged"] += 1
                continue
        else:  # "flag_only" (default) — never drop, just flag against HMA_BBOX
            bbox = config.HMA_BBOX
            in_bounds = (bbox["min_lat"] <= lat <= bbox["max_lat"]
                         and bbox["min_lon"] <= lon <= bbox["max_lon"])
            if not in_bounds:
                issues["invalid_crs_flagged"] += 1
                # not fatal — flagged only, per GEO_FILTER_MODE="flag_only"

        area = rec.get("lake_area_m2") or rec.get("area_current_m2")
        if area is not None and not (config.MIN_PLAUSIBLE_LAKE_AREA_M2 <= area <= config.MAX_PLAUSIBLE_LAKE_AREA_M2):
            issues["impossible_area"] += 1
            continue

        required_fields = [
            "elevation_m", "slope_deg", "distance_to_glacier_km",
            "rainfall_7d_mm", "rainfall_30d_mm", "temp_7d_c", "temp_30d_c",
            "area_current_m2", "area_previous_m2",
        ]
        if any(rec.get(f) is None for f in required_fields):
            issues["missing_feature_values"] += 1
            continue

        clean.append(rec)

    return clean, issues
