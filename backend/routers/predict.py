from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
import models
import schemas
from predictor import predictor

router = APIRouter(tags=["predict"])


@router.post("/predict", response_model=schemas.PredictOutput)
def predict(input: schemas.PredictInput):
    """Runs risk prediction on the 5 real GIS features. Falls back to the
    GIS-formula estimate (risk_source=GIS_DEMO_FALLBACK) until Member 1's
    model.pkl is dropped into the project root — then this automatically
    switches to risk_source=ML_MODEL with no code changes needed.
    """
    return predictor.predict(
        input.lake_area_change_pct,
        input.slope_deg,
        input.distance_to_glacier_km,
        input.rainfall_30d_mm,
        input.temp_30d_c,
    )


@router.get("/risk/{lake_id}", response_model=schemas.RiskOut)
def get_risk(lake_id: str, db: Session = Depends(get_db)):
    risk = db.query(models.LakeRisk).filter(models.LakeRisk.lake_id == lake_id).first()
    if not risk:
        raise HTTPException(status_code=404, detail="No risk data for this lake yet")
    return schemas.RiskOut(
        lake_id=risk.lake_id,
        risk_probability=risk.risk_probability,
        risk_score=risk.risk_score,
        risk_level=risk.risk_level,
        risk_source=risk.risk_source,
        explanation=risk.explanation,
    )
