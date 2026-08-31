from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List

from database import get_db
import models
import schemas

router = APIRouter(tags=["lakes"])


@router.get("/lakes", response_model=List[schemas.LakeOut])
def get_lakes(db: Session = Depends(get_db)):
    """All lakes with their current risk level, for map markers."""
    lakes = db.query(models.Lake).all()
    out = []
    for lake in lakes:
        risk = db.query(models.LakeRisk).filter(models.LakeRisk.lake_id == lake.lake_id).first()
        out.append(schemas.LakeOut(
            lake_id=lake.lake_id,
            name=lake.name,
            region=lake.region,
            latitude=lake.latitude,
            longitude=lake.longitude,
            lake_area_m2=lake.lake_area_m2,
            elevation_m=lake.elevation_m,
            slope_deg=lake.slope_deg,
            distance_to_glacier_km=lake.distance_to_glacier_km,
            data_mode=lake.data_mode,
            risk_score=risk.risk_score if risk else None,
            risk_level=risk.risk_level if risk else None,
        ))
    return out


@router.get("/lakes/{lake_id}", response_model=schemas.LakeDetailOut)
def get_lake(lake_id: str, db: Session = Depends(get_db)):
    lake = db.query(models.Lake).filter(models.Lake.lake_id == lake_id).first()
    if not lake:
        raise HTTPException(status_code=404, detail="Lake not found")

    risk = db.query(models.LakeRisk).filter(models.LakeRisk.lake_id == lake_id).first()
    latest_reading = (
        db.query(models.LakeReading)
        .filter(models.LakeReading.lake_id == lake_id)
        .order_by(desc(models.LakeReading.recorded_at))
        .first()
    )

    return schemas.LakeDetailOut(
        lake_id=lake.lake_id,
        name=lake.name,
        region=lake.region,
        latitude=lake.latitude,
        longitude=lake.longitude,
        lake_area_m2=lake.lake_area_m2,
        elevation_m=lake.elevation_m,
        slope_deg=lake.slope_deg,
        distance_to_glacier_km=lake.distance_to_glacier_km,
        data_mode=lake.data_mode,
        risk_score=risk.risk_score if risk else None,
        risk_level=risk.risk_level if risk else None,
        risk_probability=risk.risk_probability if risk else None,
        risk_source=risk.risk_source if risk else None,
        explanation=risk.explanation if risk else None,
        observation_date=latest_reading.observation_date if latest_reading else None,
        area_current_m2=latest_reading.area_current_m2 if latest_reading else None,
        area_previous_m2=latest_reading.area_previous_m2 if latest_reading else None,
        lake_area_change_m2=latest_reading.lake_area_change_m2 if latest_reading else None,
        lake_area_change_pct=latest_reading.lake_area_change_pct if latest_reading else None,
        rainfall_7d_mm=latest_reading.rainfall_7d_mm if latest_reading else None,
        rainfall_30d_mm=latest_reading.rainfall_30d_mm if latest_reading else None,
        temp_7d_c=latest_reading.temp_7d_c if latest_reading else None,
        temp_30d_c=latest_reading.temp_30d_c if latest_reading else None,
    )


@router.get("/lakes/{lake_id}/history", response_model=List[schemas.ReadingOut])
def get_lake_history(lake_id: str, db: Session = Depends(get_db)):
    lake = db.query(models.Lake).filter(models.Lake.lake_id == lake_id).first()
    if not lake:
        raise HTTPException(status_code=404, detail="Lake not found")

    readings = (
        db.query(models.LakeReading)
        .filter(models.LakeReading.lake_id == lake_id)
        .order_by(models.LakeReading.recorded_at)
        .all()
    )
    return readings
