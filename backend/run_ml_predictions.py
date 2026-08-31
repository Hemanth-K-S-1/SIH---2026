"""
run_ml_predictions.py
======================
Runs Member 1's REAL trained model (ml_model/) against the canonical raw
lake attributes (ml_model/data/glof_lakes.csv) for every lake currently in
your `lakes` table, and writes the results into `lake_risk` with
risk_source="ML_MODEL" — replacing the GIS_DEMO_FALLBACK values seed.py
put there.

This is a BATCH script, not a live per-request endpoint — Member 1's model
needs ~20 raw canonical fields (lat/lon, area history, glacier mass-balance
stats, basin/region categoricals) that aren't practical for the frontend to
send on every request. Pre-computing once and storing the result is the
right shape for a map/dashboard that just needs "what's this lake's risk
right now".

Re-run this any time Member 1 gives you an updated model.pkl or an updated
glof_lakes.csv — it's idempotent (upserts by lake_id).

USAGE:
    python run_ml_predictions.py
"""

import sys
import csv
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "ml_model"))
from predict import predict_risk  # noqa: E402

from database import SessionLocal
import models

CANONICAL_CSV = Path(__file__).parent / "ml_model" / "data" / "glof_lakes.csv"


def load_canonical_rows():
    """Loads the raw canonical CSV, keyed by GLIMS_I (== our lake_id)."""
    rows = {}
    with open(CANONICAL_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[row["GLIMS_I"]] = row
    return rows


def to_model_input(row: dict) -> dict:
    """Converts one canonical CSV row into the single-row dict-of-lists shape
    Member 1's predict_risk() expects (see their predict.py __main__ example).
    Numeric fields are cast; blanks become None so their pipeline's
    SimpleImputer can handle missing values the same way it does in training.
    """
    def num(key):
        val = row.get(key, "")
        return [float(val)] if val not in (None, "") else [None]

    def cat(key):
        return [row.get(key) or None]

    return {
        "Latitud": num("Latitud"),
        "Longitd": num("Longitd"),
        "Area": num("Area"),
        "Altitud": num("Altitud"),
        "Dist_gr": num("Dist_gr"),
        "Gr_fed": num("Gr_fed"),
        "area1990": num("area1990"),
        "area2005": num("area2005"),
        "area2018": num("area2018"),
        "mb_mean": num("mb_mean"),
        "mb_sd": num("mb_sd"),
        "mb_median": num("mb_median"),
        "mb_q25": num("mb_q25"),
        "mb_q75": num("mb_q75"),
        "Type": cat("Type"),
        "M_Basin": cat("M_Basin"),
        "Basin": cat("Basin"),
        "Sub_bsn": cat("Sub_bsn"),
        "SmmrPrZ": cat("SmmrPrZ"),
        "WtTmpZn": cat("WtTmpZn"),
        "region": cat("region"),
    }


def main():
    db = SessionLocal()
    canonical = load_canonical_rows()

    lakes = db.query(models.Lake).all()
    if not lakes:
        print("No lakes in the `lakes` table yet — run seed.py first.")
        return

    updated, skipped = 0, 0
    for lake in lakes:
        row = canonical.get(lake.lake_id)
        if row is None:
            print(f"  [skip] {lake.lake_id} — not found in ml_model/data/glof_lakes.csv")
            skipped += 1
            continue

        model_input = to_model_input(row)
        result = predict_risk(model_input)[0]  # single lake -> single result

        probability = result["risk_score"]  # predict_risk's own field name; this is 0-1
        risk_fields = dict(
            risk_probability=round(probability, 4),
            risk_score=round(probability * 100, 2),  # matches Member 1's own CSV export convention
            risk_level=result["risk_level"],
            risk_source="ML_MODEL",
            explanation=result["message"],
        )

        existing = db.query(models.LakeRisk).filter(models.LakeRisk.lake_id == lake.lake_id).first()
        if existing:
            for k, v in risk_fields.items():
                setattr(existing, k, v)
        else:
            db.add(models.LakeRisk(lake_id=lake.lake_id, **risk_fields))

        print(f"  [ok] {lake.lake_id}: risk_score={risk_fields['risk_score']} "
              f"level={risk_fields['risk_level']}")
        updated += 1

    db.commit()
    db.close()
    print(f"\nDone: {updated} lakes updated with ML_MODEL predictions, {skipped} skipped.")


if __name__ == "__main__":
    main()
