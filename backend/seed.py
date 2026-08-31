"""
Seeds the database from Member 2's real pipeline output: lakes_features.csv.

USAGE:
    python seed.py                              # looks for lakes_features.csv in this folder
    python seed.py path/to/lakes_features.csv   # or point at it explicitly

This is Member 2's actual output contract (see their feature_dictionary.md) —
columns are read as-is, no guessing/renaming needed since the pipeline's
column names are fixed and documented.

For each lake this seeds:
  - lakes:         identity + terrain fields
  - lake_readings: one snapshot row (satellite + weather observation)
  - lake_risk:     demo_risk_score/label from Member 2, clearly tagged
                    risk_source="GIS_DEMO_FALLBACK" — NOT the final AI
                    prediction. Swap in Member 1's model.pkl and re-run
                    /predict per lake once it's ready to replace this.
"""

import sys
import csv
from pathlib import Path

from database import SessionLocal, engine, Base
import models

DEFAULT_CSV = Path(__file__).parent / "lakes_features.csv"

GIS_DISCLAIMER = (
    "GIS risk indicator only (DEMO_RISK) — near-real-time / latest available "
    "satellite observation. Not a continuous real-time feed. Final AI-based "
    "GLOF risk estimation and early-warning decision support will be produced "
    "by Member 1's ML model; this system does not predict the exact time of "
    "a GLOF event."
)


def _f(row, key):
    """Float-parse a CSV field, tolerating blanks."""
    val = row.get(key)
    return float(val) if val not in (None, "") else None


def seed(csv_path: Path):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        with open(csv_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))

        for row in rows:
            lake_id = row["lake_id"]

            # --- lakes ---
            existing = db.query(models.Lake).filter(models.Lake.lake_id == lake_id).first()
            lake_fields = dict(
                lake_id=lake_id,
                name=row.get("lake_name"),
                region=row.get("region"),
                latitude=_f(row, "latitude"),
                longitude=_f(row, "longitude"),
                lake_area_m2=_f(row, "lake_area_m2"),
                elevation_m=_f(row, "elevation_m"),
                slope_deg=_f(row, "slope_deg"),
                distance_to_glacier_km=_f(row, "distance_to_glacier_km"),
                data_mode=row.get("data_mode"),
                source_dataset=row.get("source_dataset"),
            )
            if existing:
                for k, v in lake_fields.items():
                    setattr(existing, k, v)
            else:
                db.add(models.Lake(**lake_fields))

            # --- lake_readings (one snapshot per seed run) ---
            reading = models.LakeReading(
                lake_id=lake_id,
                observation_date=row.get("observation_date"),
                area_current_m2=_f(row, "area_current_m2"),
                area_previous_m2=_f(row, "area_previous_m2"),
                lake_area_change_m2=_f(row, "lake_area_change_m2"),
                lake_area_change_pct=_f(row, "lake_area_change_pct"),
                rainfall_7d_mm=_f(row, "rainfall_7d_mm"),
                rainfall_30d_mm=_f(row, "rainfall_30d_mm"),
                temp_7d_c=_f(row, "temp_7d_c"),
                temp_30d_c=_f(row, "temp_30d_c"),
                satellite_source=row.get("satellite_source"),
                weather_source=row.get("weather_source"),
                cloud_cover_pct=_f(row, "cloud_cover_pct"),
            )
            db.add(reading)

            # --- lake_risk: seeded from Member 2's demo_risk_score for now.
            # Tagged GIS_DEMO_FALLBACK so it's obvious this isn't the final
            # AI prediction. Re-run /predict (or a batch script) per lake
            # once Member 1's model.pkl is wired into predictor.py.
            score = row.get("demo_risk_score")
            label = row.get("demo_risk_label")
            risk_fields = dict(
                risk_probability=round(float(score) / 100, 2) if score else None,
                risk_score=int(round(float(score))) if score else None,
                risk_level=label,
                risk_source="GIS_DEMO_FALLBACK",
                explanation=row.get("risk_disclaimer") or GIS_DISCLAIMER,
            )
            existing_risk = db.query(models.LakeRisk).filter(models.LakeRisk.lake_id == lake_id).first()
            if existing_risk:
                for k, v in risk_fields.items():
                    setattr(existing_risk, k, v)
            else:
                db.add(models.LakeRisk(lake_id=lake_id, **risk_fields))

        db.commit()
        print(f"Seeded {len(rows)} lakes (with readings + GIS-fallback risk) from {csv_path.name}")
    finally:
        db.close()


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CSV
    if not path.exists():
        print(f"ERROR: {path} not found. Pass the path to lakes_features.csv as an argument.")
        sys.exit(1)
    seed(path)
