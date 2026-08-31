from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Lake(Base):
    __tablename__ = "lakes"

    lake_id = Column(String(64), primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    region = Column(String(100), nullable=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    lake_area_m2 = Column(Float, nullable=True)
    elevation_m = Column(Float, nullable=True)
    slope_deg = Column(Float, nullable=True)
    distance_to_glacier_km = Column(Float, nullable=True)
    data_mode = Column(String(20), nullable=True)        # REAL / SYNTHETIC (from Member 2's pipeline)
    source_dataset = Column(String(50), nullable=True)   # e.g. "canonical"
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    readings = relationship("LakeReading", back_populates="lake")
    risk = relationship("LakeRisk", back_populates="lake", uselist=False)


class LakeReading(Base):
    """One row per satellite/weather observation snapshot for a lake.
    Currently one row per Member 2 pipeline run (not true continuous
    time-series) — history accumulates as Member 2 re-runs their pipeline
    over the following days.
    """
    __tablename__ = "lake_readings"

    id = Column(Integer, primary_key=True, index=True)
    lake_id = Column(String(64), ForeignKey("lakes.lake_id"), nullable=False)
    observation_date = Column(String(20), nullable=True)   # YYYY-MM-DD, from satellite observation
    recorded_at = Column(DateTime(timezone=True), server_default=func.now())

    area_current_m2 = Column(Float, nullable=True)
    area_previous_m2 = Column(Float, nullable=True)
    lake_area_change_m2 = Column(Float, nullable=True)
    lake_area_change_pct = Column(Float, nullable=True)

    rainfall_7d_mm = Column(Float, nullable=True)
    rainfall_30d_mm = Column(Float, nullable=True)
    temp_7d_c = Column(Float, nullable=True)
    temp_30d_c = Column(Float, nullable=True)

    satellite_source = Column(String(255), nullable=True)
    weather_source = Column(String(100), nullable=True)
    cloud_cover_pct = Column(Float, nullable=True)

    lake = relationship("Lake", back_populates="readings")


class LakeRisk(Base):
    __tablename__ = "lake_risk"

    lake_id = Column(String(64), ForeignKey("lakes.lake_id"), primary_key=True)
    risk_probability = Column(Float, nullable=True)
    risk_score = Column(Float, nullable=True)  # 0-100 scale; fractional (e.g. 42.3), not always a whole number
    risk_level = Column(String(20), nullable=True)   # SAFE/WARNING/CRITICAL once ML model wired in;
                                                        # LOW/MODERATE/HIGH/SEVERE while on GIS fallback
    risk_source = Column(String(30), nullable=True)   # "ML_MODEL" or "GIS_DEMO_FALLBACK"
    explanation = Column(Text, nullable=True)          # Member 5's LLM layer, or GIS disclaimer as placeholder
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    lake = relationship("Lake", back_populates="risk")
