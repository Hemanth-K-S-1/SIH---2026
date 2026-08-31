from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class LakeOut(BaseModel):
    lake_id: str
    name: str
    region: Optional[str] = None
    latitude: float
    longitude: float
    lake_area_m2: Optional[float] = None
    elevation_m: Optional[float] = None
    slope_deg: Optional[float] = None
    distance_to_glacier_km: Optional[float] = None
    data_mode: Optional[str] = None
    # convenience fields so the frontend map can color markers without a second call
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None

    class Config:
        from_attributes = True


class LakeDetailOut(BaseModel):
    lake_id: str
    name: str
    region: Optional[str] = None
    latitude: float
    longitude: float
    lake_area_m2: Optional[float] = None
    elevation_m: Optional[float] = None
    slope_deg: Optional[float] = None
    distance_to_glacier_km: Optional[float] = None
    data_mode: Optional[str] = None

    # latest risk (from ML model once wired in, else GIS fallback)
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None
    risk_probability: Optional[float] = None
    risk_source: Optional[str] = None
    explanation: Optional[str] = None

    # latest reading snapshot
    observation_date: Optional[str] = None
    area_current_m2: Optional[float] = None
    area_previous_m2: Optional[float] = None
    lake_area_change_m2: Optional[float] = None
    lake_area_change_pct: Optional[float] = None
    rainfall_7d_mm: Optional[float] = None
    rainfall_30d_mm: Optional[float] = None
    temp_7d_c: Optional[float] = None
    temp_30d_c: Optional[float] = None


class ReadingOut(BaseModel):
    observation_date: Optional[str] = None
    recorded_at: datetime
    area_current_m2: Optional[float] = None
    area_previous_m2: Optional[float] = None
    lake_area_change_m2: Optional[float] = None
    lake_area_change_pct: Optional[float] = None
    rainfall_7d_mm: Optional[float] = None
    rainfall_30d_mm: Optional[float] = None
    temp_7d_c: Optional[float] = None
    temp_30d_c: Optional[float] = None

    class Config:
        from_attributes = True


# --- Prediction I/O — matches the REAL 5 GIS features Member 2 actually
# delivers (lake_area_change_pct, slope_deg, distance_to_glacier_km,
# rainfall_30d_mm, temp_30d_c). This replaces the earlier placeholder
# (water_level/rainfall/temperature/lake_area_change) which doesn't match
# any real data source in this project.
class PredictInput(BaseModel):
    lake_area_change_pct: float
    slope_deg: float
    distance_to_glacier_km: float
    rainfall_30d_mm: float
    temp_30d_c: float


class PredictOutput(BaseModel):
    risk_probability: float
    risk_score: float
    risk_level: str
    risk_source: str  # "ML_MODEL" or "GIS_DEMO_FALLBACK"


class RiskOut(BaseModel):
    lake_id: str
    risk_probability: Optional[float] = None
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None
    risk_source: Optional[str] = None
    explanation: Optional[str] = None
