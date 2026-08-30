"""
weather_data.py
================
Weather / reanalysis features for each lake: recent rainfall and
temperature, which are relevant GLOF precursors (heavy rain / warm spells
raise lake levels and accelerate glacial melt).

Real source: ERA5-Land reanalysis (Copernicus Climate Data Store), expected
as a local extract under data/raw/weather/ — either a small NetCDF file
(read with xarray, if installed) or a simple per-lake CSV export (no extra
dependencies required). Falls back to synthetic values otherwise.
"""

from __future__ import annotations

import csv
import random
from pathlib import Path
from typing import Optional

from . import config
from .satellite_data import SourceStatus, _find_first_existing


class ERA5Adapter:
    """Provides rainfall_7d_mm, rainfall_30d_mm, temp_7d_c, temp_30d_c."""

    def __init__(self, status: SourceStatus, rng: random.Random):
        self.status = status
        self.rng = rng
        self._csv_rows: Optional[dict[str, dict]] = None
        self._nc_dataset = None
        self._checked_nc = False
        self._checked_csv = False
        self._warned_no_source = False

    # -- discovery ---------------------------------------------------
    def _load_csv_lookup(self) -> dict[str, dict]:
        if self._checked_csv:
            return self._csv_rows or {}
        self._checked_csv = True
        self._csv_rows = {}
        path = _find_first_existing(config.RAW_WEATHER_DIR, ["era5_land.csv", "weather.csv"])
        if path is None:
            return {}
        try:
            with open(path, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    key = row.get("lake_id")
                    if key:
                        self._csv_rows[key] = row
        except Exception as exc:  # noqa: BLE001
            print(f"  [weather] failed reading {path.name}: {exc}")
        return self._csv_rows

    def _load_netcdf(self):
        if self._checked_nc:
            return self._nc_dataset
        self._checked_nc = True
        path = _find_first_existing(config.RAW_WEATHER_DIR, ["era5_land.nc"])
        if path is None:
            return None
        try:
            import xarray as xr  # type: ignore
            self._nc_dataset = xr.open_dataset(path)
        except Exception as exc:  # noqa: BLE001
            print(f"  [weather] xarray/NetCDF unavailable or failed to open {path.name}: {exc}")
            self._nc_dataset = None
        return self._nc_dataset

    # -- public API ----------------------------------------------------
    def get_weather_features(self, lake: dict) -> dict:
        if config.USE_REAL_DATA:
            csv_rows = self._load_csv_lookup()
            row = csv_rows.get(lake["lake_id"])
            if row:
                try:
                    self.status.__dict__.setdefault("weather", None)
                    result = {
                        "rainfall_7d_mm": float(row["rainfall_7d_mm"]),
                        "rainfall_30d_mm": float(row["rainfall_30d_mm"]),
                        "temp_7d_c": float(row["temp_7d_c"]),
                        "temp_30d_c": float(row["temp_30d_c"]),
                    }
                    return self._tag(result, "REAL: ERA5-Land local CSV extract")
                except (KeyError, ValueError) as exc:
                    print(f"  [weather] malformed CSV row for {lake['lake_id']}: {exc}")

            ds = self._load_netcdf()
            if ds is not None:
                try:
                    result = self._read_from_netcdf(ds, lake)
                    return self._tag(result, "REAL: ERA5-Land local NetCDF extract")
                except Exception as exc:  # noqa: BLE001
                    print(f"  [weather] NetCDF lookup failed for {lake['lake_id']}: {exc}")

            if not self._warned_no_source:
                print("  [weather] no ERA5-Land data available "
                      "-> synthetic rainfall/temperature used for all lakes")
                self._warned_no_source = True

        return self._tag(self._synthetic(), "SYNTHETIC (DEMO)")

    def _tag(self, result: dict, source: str) -> dict:
        # weather source isn't in SourceStatus by default (added dynamically
        # for reporting since it's a per-lake, not global, choice in mixed runs)
        result["weather_source"] = source
        return result

    def _read_from_netcdf(self, ds, lake: dict) -> dict:
        point = ds.sel(latitude=lake["latitude"], longitude=lake["longitude"], method="nearest")
        rain = point["tp"].values  # total precipitation, expected m/day in ERA5-Land
        temp = point["t2m"].values  # 2m temperature in K
        rain_mm = rain * 1000.0
        temp_c = temp - 273.15
        return {
            "rainfall_7d_mm": round(float(rain_mm[-7:].sum()), 1),
            "rainfall_30d_mm": round(float(rain_mm[-30:].sum()), 1),
            "temp_7d_c": round(float(temp_c[-7:].mean()), 2),
            "temp_30d_c": round(float(temp_c[-30:].mean()), 2),
        }

    def _synthetic(self) -> dict:
        return {
            "rainfall_7d_mm": round(self.rng.uniform(*config.SYNTHETIC_RAINFALL_7D_RANGE_MM), 1),
            "rainfall_30d_mm": round(self.rng.uniform(*config.SYNTHETIC_RAINFALL_30D_RANGE_MM), 1),
            "temp_7d_c": round(self.rng.uniform(*config.SYNTHETIC_TEMP_7D_RANGE_C), 2),
            "temp_30d_c": round(self.rng.uniform(*config.SYNTHETIC_TEMP_30D_RANGE_C), 2),
        }
