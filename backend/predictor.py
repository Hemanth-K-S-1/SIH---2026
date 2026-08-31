import os
import joblib

MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.pkl")

# Feature order — Member 1's model.pkl MUST expect features in exactly this
# order. This matches the real GIS features Member 2 actually delivers.
FEATURE_ORDER = [
    "lake_area_change_pct",
    "slope_deg",
    "distance_to_glacier_km",
    "rainfall_30d_mm",
    "temp_30d_c",
]

# Same weights/bins as Member 2's demo_risk_score formula (config.py /
# gis_features.py), so the fallback the backend uses before Member 1's real
# model arrives is numerically consistent with what's already shown in
# Member 2's data — not a second, contradictory "dummy" number.
_WEIGHTS = {
    "lake_area_change_pct": 0.35,
    "slope_deg": 0.20,
    "distance_to_glacier_km": 0.20,  # inverted: closer = higher hazard
    "rainfall_30d_mm": 0.15,
    "temp_30d_c": 0.10,
}
_RANGES = {
    "lake_area_change_pct": (-10, 40),
    "slope_deg": (0, 45),
    "distance_to_glacier_km": (0, 15),  # inverted
    "rainfall_30d_mm": (0, 400),
    "temp_30d_c": (-8, 16),
}


def _normalize(value, lo, hi, invert=False):
    if hi == lo:
        return 50.0
    v = max(lo, min(hi, value))
    score = (v - lo) / (hi - lo) * 100.0
    return 100.0 - score if invert else score


class Predictor:
    def __init__(self):
        self.model = None
        if os.path.exists(MODEL_PATH):
            self.model = joblib.load(MODEL_PATH)
            print(f"[predictor] Loaded real model from {MODEL_PATH}")
        else:
            print("[predictor] No model.pkl found — using GIS-formula fallback "
                  "(same weights as Member 2's demo_risk_score, until Member 1's model lands)")

    def predict(self, lake_area_change_pct, slope_deg, distance_to_glacier_km,
                rainfall_30d_mm, temp_30d_c) -> dict:
        if self.model is None:
            score = self._gis_fallback_score(
                lake_area_change_pct, slope_deg, distance_to_glacier_km,
                rainfall_30d_mm, temp_30d_c,
            )
            source = "GIS_DEMO_FALLBACK"
        else:
            features = [[lake_area_change_pct, slope_deg, distance_to_glacier_km,
                         rainfall_30d_mm, temp_30d_c]]
            proba = self.model.predict_proba(features)[0][1]
            score = int(round(proba * 100))
            source = "ML_MODEL"

        level = self._level_from_score(score, source)
        return {
            "risk_probability": round(score / 100, 2),
            "risk_score": score,
            "risk_level": level,
            "risk_source": source,
        }

    @staticmethod
    def _gis_fallback_score(area_change_pct, slope_deg, glacier_dist_km, rainfall_30d, temp_30d) -> int:
        area_score = _normalize(area_change_pct, *_RANGES["lake_area_change_pct"])
        slope_score = _normalize(slope_deg, *_RANGES["slope_deg"])
        glacier_score = _normalize(glacier_dist_km, *_RANGES["distance_to_glacier_km"], invert=True)
        rain_score = _normalize(rainfall_30d, *_RANGES["rainfall_30d_mm"])
        temp_score = _normalize(temp_30d, *_RANGES["temp_30d_c"])

        weighted = (
            area_score * _WEIGHTS["lake_area_change_pct"]
            + slope_score * _WEIGHTS["slope_deg"]
            + glacier_score * _WEIGHTS["distance_to_glacier_km"]
            + rain_score * _WEIGHTS["rainfall_30d_mm"]
            + temp_score * _WEIGHTS["temp_30d_c"]
        )
        return int(round(min(100.0, max(0.0, weighted))))

    @staticmethod
    def _level_from_score(score: int, source: str) -> str:
        if source == "ML_MODEL":
            # final AI risk levels
            if score > 75:
                return "CRITICAL"
            elif score > 40:
                return "WARNING"
            return "SAFE"
        else:
            # GIS-only fallback — matches Member 2's LOW/MODERATE/HIGH/SEVERE bins,
            # kept visually distinct from ML's SAFE/WARNING/CRITICAL so the demo
            # never implies this is the final AI prediction
            if score >= 75:
                return "SEVERE"
            elif score >= 50:
                return "HIGH"
            elif score >= 25:
                return "MODERATE"
            return "LOW"


# Singleton — reused across requests, model loaded once at startup
predictor = Predictor()
