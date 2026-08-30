"""
satellite_data.py
=================

Adapters that know how to fetch (or synthesize) the raw geospatial
ingredients of the pipeline:

    * LakeInventoryAdapter  -> project-selected glacial lakes
    * SentinelAdapter       -> satellite-derived lake area
    * DEMAdapter            -> elevation + slope
    * GlacierAdapter        -> nearest-glacier distance

The lake inventory first uses the project's selected 40 real lakes
from:

    ml/data/processed/project_40_lakes.csv

If that file is unavailable, the original Person 2 real-data and
synthetic fallback behaviour is preserved.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import pandas as pd

from . import config


# ---------------------------------------------------------------------------
# Small shared helpers
# ---------------------------------------------------------------------------

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km. Pure-python."""
    r = 6371.0088

    p1 = math.radians(lat1)
    p2 = math.radians(lat2)

    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)

    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(p1)
        * math.cos(p2)
        * math.sin(dlmb / 2) ** 2
    )

    return 2 * r * math.asin(
        min(1, math.sqrt(a))
    )


def _find_first_existing(
    directory: Path,
    candidates: list[str]
) -> Optional[Path]:

    for name in candidates:
        p = directory / name

        if p.exists():
            return p

    return None


# ---------------------------------------------------------------------------
# Source status
# ---------------------------------------------------------------------------

@dataclass
class SourceStatus:

    lake_inventory: str = "not run"
    satellite_area: str = "not run"
    dem: str = "not run"
    glacier: str = "not run"

    def as_dict(self) -> dict:

        return {
            "lake_inventory_source": self.lake_inventory,
            "satellite_area_source": self.satellite_area,
            "dem_source": self.dem,
            "glacier_source": self.glacier,
        }


# ---------------------------------------------------------------------------
# A) Glacial lake inventory
# ---------------------------------------------------------------------------

class LakeInventoryAdapter:
    """
    Loads the base list of lakes.

    Priority:

    1. Project-selected 40 real lakes
    2. Existing Person 2 local HMA/RGI inventory
    3. Synthetic fallback
    """

    def __init__(
        self,
        status: SourceStatus,
        rng: random.Random
    ):

        self.status = status
        self.rng = rng

    def load(self) -> list[dict]:

        # ---------------------------------------------------------------
        # FIRST PRIORITY:
        # Project-selected 40 real lakes
        # ---------------------------------------------------------------

        project_file = (
            Path(__file__).resolve().parent.parent
            / "ml"
            / "data"
            / "processed"
            / "project_40_lakes.csv"
        )

        if project_file.exists():

            try:

                df = pd.read_csv(project_file)

                required_columns = [
                    "project_id",
                    "GLIMS_I",
                    "region",
                    "Latitud",
                    "Longitd",
                    "Area",
                ]

                missing = [
                    col
                    for col in required_columns
                    if col not in df.columns
                ]

                if missing:

                    raise ValueError(
                        f"Missing columns: {missing}"
                    )

                lakes = []

                for _, row in df.iterrows():

                    lakes.append(
                        {
                            "lake_id": str(
                                row["project_id"]
                            ),

                            "lake_name": str(
                                row["GLIMS_I"]
                            ),

                            "region": str(
                                row["region"]
                            ),

                            "latitude": float(
                                row["Latitud"]
                            ),

                            "longitude": float(
                                row["Longitd"]
                            ),

                            # Original ML dataset Area is km².
                            # Person 2 expects m².
                            "lake_area_m2": float(
                                row["Area"]
                            ) * 1_000_000,

                            # Keep historical information where
                            # available for downstream integration.
                            "historical_id": int(
                                row["ID"]
                            ) if "ID" in df.columns else None,

                            "historical_glof": int(
                                row["GLOF"]
                            ) if "GLOF" in df.columns else None,

                            "historical_altitude_m": float(
                                row["Altitud"]
                            ) if "Altitud" in df.columns else None,

                            "historical_glacier_distance_km": float(
                                row["Dist_gr"]
                            ) if "Dist_gr" in df.columns else None,

                            "historical_glacier_fed": int(
                                row["Gr_fed"]
                            ) if "Gr_fed" in df.columns else None,
                        }
                    )

                if len(lakes) != 40:

                    raise ValueError(
                        f"Expected 40 project lakes, "
                        f"found {len(lakes)}"
                    )

                self.status.lake_inventory = (
                    "REAL PROJECT DATA: "
                    "40 selected lakes"
                )

                print(
                    f"  Loaded {len(lakes)} lakes "
                    "[REAL PROJECT DATA]"
                )

                return lakes

            except Exception as exc:

                print(
                    "  [project inventory] "
                    f"failed to load {project_file}: {exc}"
                )

        # ---------------------------------------------------------------
        # SECOND PRIORITY:
        # Original Person 2 real-data inventory
        # ---------------------------------------------------------------

        if config.USE_REAL_DATA:

            local = _find_first_existing(
                config.RAW_LAKES_DIR,
                config.LAKE_INVENTORY_CANDIDATES
            )

            if local is not None:

                try:

                    lakes = self._load_local_geojson(
                        local
                    )

                    if lakes:

                        self.status.lake_inventory = (
                            f"REAL: local file "
                            f"({local.name})"
                        )

                        return lakes

                except Exception as exc:

                    print(
                        "  [lake inventory] "
                        f"failed to parse "
                        f"{local.name}: {exc}"
                    )

            print(
                "  [lake inventory] no usable "
                "local HMA/RGI lake file found "
                f"in {config.RAW_LAKES_DIR} "
                "-> falling back to synthetic lakes"
            )

        # ---------------------------------------------------------------
        # THIRD PRIORITY:
        # Synthetic fallback
        # ---------------------------------------------------------------

        self.status.lake_inventory = (
            "SYNTHETIC (DEMO)"
        )

        return self._generate_synthetic()

    # ------------------------------------------------------------------
    # Real GeoJSON / SHP loader
    # ------------------------------------------------------------------

    def _load_local_geojson(
        self,
        path: Path
    ) -> list[dict]:

        if (
            path.suffix.lower() != ".geojson"
            and path.suffix.lower() != ".json"
        ):

            try:

                import geopandas as gpd

            except ImportError:

                print(
                    "  [lake inventory] "
                    "geopandas not installed; "
                    f"cannot read {path.name}"
                )

                return []

            gdf = gpd.read_file(path)

            gdf = gdf.to_crs(
                epsg=4326
            )

            lakes = []

            for i, row in gdf.iterrows():

                centroid = row.geometry.centroid

                lakes.append(
                    {
                        "lake_id": str(
                            row.get(
                                "lake_id",
                                f"HMA_{i:04d}"
                            )
                        ),

                        "lake_name": str(
                            row.get(
                                "lake_name",
                                row.get(
                                    "name",
                                    f"Unnamed Lake {i}"
                                )
                            )
                        ),

                        "region": str(
                            row.get(
                                "region",
                                "Unknown"
                            )
                        ),

                        "latitude": float(
                            centroid.y
                        ),

                        "longitude": float(
                            centroid.x
                        ),

                        "lake_area_m2": (
                            float(
                                row.geometry.area
                                * 1e6
                            )
                            if row.geometry.area < 1
                            else float(
                                row.get(
                                    "area_m2",
                                    0.0
                                )
                            )
                        ),
                    }
                )

            return lakes

        with open(
            path,
            "r",
            encoding="utf-8"
        ) as f:

            gj = json.load(f)

        lakes = []

        for i, feat in enumerate(
            gj.get("features", [])
        ):

            props = (
                feat.get(
                    "properties",
                    {}
                )
                or {}
            )

            geom = (
                feat.get(
                    "geometry",
                    {}
                )
                or {}
            )

            lat, lon = (
                self._centroid_from_geometry(
                    geom
                )
            )

            if lat is None:

                continue

            lakes.append(
                {
                    "lake_id": str(
                        props.get(
                            "lake_id"
                        )
                        or props.get(
                            "id"
                        )
                        or f"HMA_{i:04d}"
                    ),

                    "lake_name": str(
                        props.get(
                            "lake_name"
                        )
                        or props.get(
                            "name"
                        )
                        or f"Unnamed Lake {i}"
                    ),

                    "region": str(
                        props.get(
                            "region"
                        )
                        or props.get(
                            "state"
                        )
                        or "Unknown"
                    ),

                    "latitude": lat,

                    "longitude": lon,

                    "lake_area_m2": float(
                        props.get(
                            "area_m2"
                        )
                        or props.get(
                            "lake_area_m2"
                        )
                        or 0.0
                    ),
                }
            )

        return lakes

    # ------------------------------------------------------------------
    # Geometry centroid
    # ------------------------------------------------------------------

    @staticmethod
    def _centroid_from_geometry(
        geom: dict
    ) -> tuple[
        Optional[float],
        Optional[float]
    ]:

        gtype = geom.get(
            "type"
        )

        coords = geom.get(
            "coordinates"
        )

        if not coords:

            return None, None

        try:

            if gtype == "Point":

                lon, lat = coords[0], coords[1]

                return lat, lon

            if gtype == "Polygon":

                ring = coords[0]

            elif gtype == "MultiPolygon":

                ring = coords[0][0]

            else:

                return None, None

            xs = [
                c[0]
                for c in ring
            ]

            ys = [
                c[1]
                for c in ring
            ]

            return (
                sum(ys) / len(ys),
                sum(xs) / len(xs)
            )

        except (
            IndexError,
            TypeError,
            ZeroDivisionError
        ):

            return None, None

    # ------------------------------------------------------------------
    # Synthetic fallback
    # ------------------------------------------------------------------

    def _generate_synthetic(
        self
    ) -> list[dict]:

        n = self.rng.randint(
            config.SYNTHETIC_MIN_LAKES,
            config.SYNTHETIC_MAX_LAKES
        )

        bbox = config.STUDY_AREA_BBOX

        lakes = []

        for i in range(n):

            lat = round(
                self.rng.uniform(
                    bbox["min_lat"],
                    bbox["max_lat"]
                ),
                5
            )

            lon = round(
                self.rng.uniform(
                    bbox["min_lon"],
                    bbox["max_lon"]
                ),
                5
            )

            region = self.rng.choice(
                config.REGIONS
            )

            area = round(
                self.rng.uniform(
                    *config.SYNTHETIC_LAKE_AREA_RANGE_M2
                ),
                1
            )

            lakes.append(
                {
                    "lake_id": (
                        f"SYN_{i+1:03d}"
                    ),

                    "lake_name": (
                        f"{region.split()[0]} "
                        f"Glacial Lake {i+1}"
                    ),

                    "region": region,

                    "latitude": lat,

                    "longitude": lon,

                    "lake_area_m2": area,
                }
            )

        return lakes


# ---------------------------------------------------------------------------
# B) Satellite-derived lake area
# ---------------------------------------------------------------------------

class SentinelAdapter:

    def __init__(
        self,
        status: SourceStatus,
        rng: random.Random
    ):

        self.status = status
        self.rng = rng

        self._gee_ready: Optional[bool] = None

        self._warned_no_source = False

    def _try_init_gee(self) -> bool:

        if self._gee_ready is not None:

            return self._gee_ready

        if not (
            config.USE_REAL_DATA
            and config.ENABLE_GEE
        ):

            self._gee_ready = False

            return False

        try:

            import ee

            ee.Initialize()

            self._gee_ready = True

        except Exception as exc:

            print(
                "  [satellite] "
                "Google Earth Engine unavailable "
                f"({type(exc).__name__}: {exc}) "
                "-> local/synthetic fallback"
            )

            self._gee_ready = False

        return self._gee_ready

    def get_area_observations(
        self,
        lake: dict
    ) -> dict:

        if config.USE_REAL_DATA:

            if self._try_init_gee():

                try:

                    result = (
                        self._fetch_from_gee(
                            lake
                        )
                    )

                    self.status.satellite_area = (
                        "REAL: Sentinel-2 via "
                        "Google Earth Engine "
                        "(NDWI/MNDWI)"
                    )

                    return result

                except Exception as exc:

                    print(
                        "  [satellite] "
                        f"GEE fetch failed for "
                        f"{lake['lake_id']}: {exc}"
                    )

            local_result = (
                self._try_local_raster(
                    lake
                )
            )

            if local_result is not None:

                self.status.satellite_area = (
                    "REAL: local Sentinel-2 "
                    "derived raster"
                )

                return local_result

            if not self._warned_no_source:

                print(
                    "  [satellite] "
                    "no real Sentinel-2 source "
                    "available -> synthetic "
                    "area/change used"
                )

                self._warned_no_source = True

        if self.status.satellite_area == "not run":

            self.status.satellite_area = (
                "SYNTHETIC (DEMO)"
            )

        return self._synthetic_observation(
            lake
        )

    def _fetch_from_gee(
        self,
        lake: dict
    ) -> dict:

        import ee

        point = ee.Geometry.Point(
            [
                lake["longitude"],
                lake["latitude"]
            ]
        )

        aoi = point.buffer(
            1500
        )

        def mndwi_water_area(
            collection,
            days_back_start,
            days_back_end
        ):

            end = (
                datetime.utcnow()
                - timedelta(
                    days=days_back_start
                )
            )

            start = (
                datetime.utcnow()
                - timedelta(
                    days=days_back_end
                )
            )

            ic = (
                collection
                .filterBounds(aoi)
                .filterDate(
                    start.strftime(
                        "%Y-%m-%d"
                    ),
                    end.strftime(
                        "%Y-%m-%d"
                    )
                )
                .filter(
                    ee.Filter.lt(
                        "CLOUDY_PIXEL_PERCENTAGE",
                        40
                    )
                )
                .sort(
                    "CLOUDY_PIXEL_PERCENTAGE"
                )
            )

            img = ic.first()

            mndwi = (
                img
                .normalizedDifference(
                    ["B3", "B11"]
                )
                .rename("MNDWI")
            )

            water = mndwi.gt(
                0.2
            )

            area_img = (
                water
                .multiply(
                    ee.Image.pixelArea()
                )
            )

            stats = area_img.reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=aoi,
                scale=10,
                maxPixels=1e9
            )

            date_str = (
                ee.Date(
                    img.get(
                        "system:time_start"
                    )
                )
                .format(
                    "YYYY-MM-dd"
                )
                .getInfo()
            )

            return (
                float(
                    stats
                    .get("MNDWI")
                    .getInfo()
                    or 0.0
                ),
                date_str
            )

        s2 = ee.ImageCollection(
            "COPERNICUS/S2_SR_HARMONIZED"
        )

        area_current, date_current = (
            mndwi_water_area(
                s2,
                0,
                60
            )
        )

        area_previous, date_previous = (
            mndwi_water_area(
                s2,
                180,
                420
            )
        )

        return {
            "observation_date": date_current,

            "previous_observation_date": (
                date_previous
            ),

            "satellite_source": (
                "Sentinel-2 "
                "(COPERNICUS/S2_SR_HARMONIZED, "
                "MNDWI)"
            ),

            "area_current_m2": round(
                area_current,
                1
            ),

            "area_previous_m2": round(
                area_previous,
                1
            ),

            "cloud_cover_pct": None,
        }

    def _try_local_raster(
        self,
        lake: dict
    ) -> Optional[dict]:

        lookup_path = (
            config.RAW_LAKES_DIR
            / "local_area_observations.csv"
        )

        if not lookup_path.exists():

            return None

        try:

            import csv as _csv

            with open(
                lookup_path,
                newline="",
                encoding="utf-8"
            ) as f:

                for row in _csv.DictReader(f):

                    if (
                        row.get("lake_id")
                        == lake["lake_id"]
                    ):

                        return {
                            "observation_date": (
                                row.get(
                                    "observation_date",
                                    ""
                                )
                            ),

                            "previous_observation_date": (
                                row.get(
                                    "previous_observation_date",
                                    ""
                                )
                            ),

                            "satellite_source": (
                                "Sentinel-2 "
                                "(local pre-processed "
                                "NDWI/MNDWI export)"
                            ),

                            "area_current_m2": float(
                                row.get(
                                    "area_current_m2",
                                    0
                                )
                                or 0
                            ),

                            "area_previous_m2": float(
                                row.get(
                                    "area_previous_m2",
                                    0
                                )
                                or 0
                            ),

                            "cloud_cover_pct": (
                                float(
                                    row[
                                        "cloud_cover_pct"
                                    ]
                                )
                                if row.get(
                                    "cloud_cover_pct"
                                )
                                else None
                            ),
                        }

        except Exception as exc:

            print(
                "  [satellite] "
                f"failed reading local area "
                f"lookup: {exc}"
            )

        return None

    def _synthetic_observation(
        self,
        lake: dict
    ) -> dict:

        base_area = (
            lake.get(
                "lake_area_m2"
            )
            or self.rng.uniform(
                *config.SYNTHETIC_LAKE_AREA_RANGE_M2
            )
        )

        change_pct = self.rng.uniform(
            *config.SYNTHETIC_AREA_CHANGE_PCT_RANGE
        )

        area_previous = (
            base_area
            / (
                1
                + change_pct / 100.0
            )
        )

        today = datetime.utcnow()

        obs_date = (
            today
            - timedelta(
                days=self.rng.randint(
                    1,
                    25
                )
            )
        )

        prev_date = (
            obs_date
            - timedelta(
                days=self.rng.randint(
                    150,
                    400
                )
            )
        )

        return {
            "observation_date": (
                obs_date.strftime(
                    "%Y-%m-%d"
                )
            ),

            "previous_observation_date": (
                prev_date.strftime(
                    "%Y-%m-%d"
                )
            ),

            "satellite_source": (
                "SYNTHETIC (DEMO) - "
                "simulated Sentinel-2 "
                "style observation"
            ),

            "area_current_m2": round(
                base_area,
                1
            ),

            "area_previous_m2": round(
                max(
                    area_previous,
                    1.0
                ),
                1
            ),

            "cloud_cover_pct": round(
                self.rng.uniform(
                    0,
                    30
                ),
                1
            ),
        }


# ---------------------------------------------------------------------------
# C) DEM
# ---------------------------------------------------------------------------

class DEMAdapter:

    def __init__(
        self,
        status: SourceStatus,
        rng: random.Random
    ):

        self.status = status
        self.rng = rng

        self._dem_path: Optional[Path] = None
        self._checked = False
        self._warned_no_source = False

    def _locate_dem(
        self
    ) -> Optional[Path]:

        if not self._checked:

            self._dem_path = (
                _find_first_existing(
                    config.RAW_DEM_DIR,
                    config.DEM_CANDIDATES
                )
            )

            self._checked = True

        return self._dem_path

    def get_elevation_slope(
        self,
        lat: float,
        lon: float
    ) -> dict:

        if config.USE_REAL_DATA:

            dem_path = self._locate_dem()

            if dem_path is not None:

                try:

                    result = (
                        self._read_dem(
                            dem_path,
                            lat,
                            lon
                        )
                    )

                    self.status.dem = (
                        "REAL: Copernicus DEM "
                        f"local file "
                        f"({dem_path.name})"
                    )

                    return result

                except Exception as exc:

                    print(
                        "  [dem] failed reading "
                        f"{dem_path.name} at "
                        f"({lat},{lon}): {exc}"
                    )

            elif not self._warned_no_source:

                print(
                    "  [dem] no Copernicus DEM "
                    "GeoTIFF found -> synthetic "
                    "elevation/slope used"
                )

                self._warned_no_source = True

        if self.status.dem == "not run":

            self.status.dem = (
                "SYNTHETIC (DEMO)"
            )

        return self._synthetic(
            lat,
            lon
        )

    def _read_dem(
        self,
        path: Path,
        lat: float,
        lon: float
    ) -> dict:

        import numpy as np
        import rasterio
        from rasterio.windows import Window

        with rasterio.open(path) as src:

            row, col = src.index(
                lon,
                lat
            )

            half = 2

            window = Window(
                col - half,
                row - half,
                half * 2 + 1,
                half * 2 + 1
            )

            arr = src.read(
                1,
                window=window,
                boundless=True,
                fill_value=(
                    src.nodata
                    if src.nodata is not None
                    else 0
                )
            )

            elevation = float(
                arr[half, half]
            )

            px_w = abs(
                src.transform.a
            )

            px_h = abs(
                src.transform.e
            )

            m_per_deg_lat = 111320.0

            m_per_deg_lon = (
                111320.0
                * math.cos(
                    math.radians(
                        lat
                    )
                )
            )

            dz_dx = (
                arr[
                    half,
                    half + 1
                ]
                - arr[
                    half,
                    half - 1
                ]
            ) / (
                2
                * px_w
                * m_per_deg_lon
            )

            dz_dy = (
                arr[
                    half + 1,
                    half
                ]
                - arr[
                    half - 1,
                    half
                ]
            ) / (
                2
                * px_h
                * m_per_deg_lat
            )

            slope_rad = math.atan(
                math.sqrt(
                    float(dz_dx) ** 2
                    + float(dz_dy) ** 2
                )
            )

            slope_deg = math.degrees(
                slope_rad
            )

        return {
            "elevation_m": round(
                elevation,
                1
            ),

            "slope_deg": round(
                slope_deg,
                2
            )
        }

    def _synthetic(
        self,
        lat: float,
        lon: float
    ) -> dict:

        elevation = round(
            self.rng.uniform(
                *config.SYNTHETIC_ELEVATION_RANGE_M
            ),
            1
        )

        slope = round(
            self.rng.uniform(
                *config.SYNTHETIC_SLOPE_RANGE_DEG
            ),
            2
        )

        return {
            "elevation_m": elevation,
            "slope_deg": slope
        }


# ---------------------------------------------------------------------------
# D) Glacier proximity
# ---------------------------------------------------------------------------

class GlacierAdapter:

    def __init__(
        self,
        status: SourceStatus,
        rng: random.Random
    ):

        self.status = status
        self.rng = rng

        self._glacier_points: Optional[
            list[tuple[float, float]]
        ] = None

        self._loaded = False
        self._warned_no_source = False

    def _load_glacier_vertices(
        self
    ) -> list[tuple[float, float]]:

        if self._loaded:

            return (
                self._glacier_points
                or []
            )

        self._loaded = True

        self._glacier_points = []

        path = _find_first_existing(
            config.RAW_GLACIERS_DIR,
            config.GLACIER_CANDIDATES
        )

        if path is None:

            return []

        try:

            if path.suffix.lower() in (
                ".geojson",
                ".json"
            ):

                with open(
                    path,
                    "r",
                    encoding="utf-8"
                ) as f:

                    gj = json.load(f)

                pts = []

                for feat in gj.get(
                    "features",
                    []
                ):

                    geom = (
                        feat.get(
                            "geometry",
                            {}
                        )
                        or {}
                    )

                    pts.extend(
                        self._extract_vertices(
                            geom
                        )
                    )

                self._glacier_points = pts

            else:

                import geopandas as gpd

                gdf = (
                    gpd
                    .read_file(path)
                    .to_crs(epsg=4326)
                )

                pts = []

                for geom in gdf.geometry:

                    if geom is None:

                        continue

                    b = geom.bounds

                    pts.append(
                        (
                            (b[1] + b[3]) / 2,
                            (b[0] + b[2]) / 2
                        )
                    )

                self._glacier_points = pts

        except Exception as exc:

            print(
                "  [glacier] failed reading "
                f"{path.name}: {exc}"
            )

            self._glacier_points = []

        return (
            self._glacier_points
        )

    @staticmethod
    def _extract_vertices(
        geom: dict
    ) -> list[tuple[float, float]]:

        gtype = geom.get(
            "type"
        )

        coords = geom.get(
            "coordinates"
        )

        pts: list[
            tuple[float, float]
        ] = []

        if not coords:

            return pts

        try:

            if gtype == "Polygon":

                for lon, lat in coords[0]:

                    pts.append(
                        (lat, lon)
                    )

            elif gtype == "MultiPolygon":

                for poly in coords:

                    for lon, lat in poly[0]:

                        pts.append(
                            (lat, lon)
                        )

            elif gtype == "Point":

                pts.append(
                    (
                        coords[1],
                        coords[0]
                    )
                )

        except (
            TypeError,
            ValueError
        ):

            pass

        return pts

    def get_distance_km(
        self,
        lat: float,
        lon: float
    ) -> dict:

        if config.USE_REAL_DATA:

            pts = (
                self._load_glacier_vertices()
            )

            if pts:

                nearest = min(
                    haversine_km(
                        lat,
                        lon,
                        p_lat,
                        p_lon
                    )
                    for p_lat, p_lon in pts
                )

                self.status.glacier = (
                    "REAL: RGI/GLIMS local "
                    "glacier layer"
                )

                return {
                    "distance_to_glacier_km": round(
                        nearest,
                        3
                    )
                }

            if not self._warned_no_source:

                print(
                    "  [glacier] no RGI/GLIMS "
                    "layer found -> synthetic "
                    "glacier distance used"
                )

                self._warned_no_source = True

        if self.status.glacier == "not run":

            self.status.glacier = (
                "SYNTHETIC (DEMO)"
            )

        return self._synthetic()

    def _synthetic(self) -> dict:

        return {
            "distance_to_glacier_km": round(
                self.rng.uniform(
                    *config.SYNTHETIC_GLACIER_DIST_RANGE_KM
                ),
                3
            )
        }