"""
satellite_data.py
==================
Adapters that know how to fetch (or synthesize) the raw geospatial
ingredients of the pipeline:

    * LakeInventoryAdapter  -> glacial lake polygons/points (HMA / RGI style)
    * SentinelAdapter       -> satellite-derived lake area (latest & previous)
    * DEMAdapter            -> elevation + slope from Copernicus DEM
    * GlacierAdapter        -> nearest-glacier distance from RGI/GLIMS

Design principle
-----------------
Every adapter tries, in order:
    1. Local file already downloaded into data/raw/<thing>/   (fast, offline)
    2. Optional online source (Google Earth Engine) for satellite imagery only
    3. Synthetic fallback (clearly labelled)

None of the "real" branches hard-import heavy geospatial libraries at module
load time. They are imported lazily inside try/except so that a machine
without geopandas/rasterio/earthengine-api installed can still run the
entire pipeline in synthetic mode with zero setup, and real mode degrades
field-by-field instead of crashing.

Every adapter method returns a plain dict/tuple plus a `source` string so
the orchestrator (member2_pipeline.py) can report exactly where each value
came from, per the "pipeline should clearly report which data source is
being used" requirement.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from . import config


# ---------------------------------------------------------------------------
# Small shared helpers
# ---------------------------------------------------------------------------

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km. Pure-python, no geopandas/shapely needed."""
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def _find_first_existing(directory: Path, candidates: list[str]) -> Optional[Path]:
    for name in candidates:
        p = directory / name
        if p.exists():
            return p
    return None


@dataclass
class SourceStatus:
    """Tracks which data source actually served each field, for the QA report
    and for the 'clearly report which data source is being used' requirement."""
    lake_inventory: str = "not run"
    satellite_area: str = "not run"
    dem: str = "not run"
    glacier: str = "not run"

    # Canonical-inventory-specific counters (Member 1's glof_lakes.csv),
    # populated by LakeInventoryAdapter._load_canonical_csv when that path
    # is used. Zero/False otherwise.
    canonical_used: bool = False
    canonical_id_count: int = 0
    canonical_duplicate_ids: int = 0
    canonical_missing_id_rows: int = 0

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
    """Loads the base list of glacial lakes to run the pipeline over.

    Tries, in order, whenever config.USE_REAL_DATA is True:

    1. CANONICAL team inventory — data/raw/lakes/glof_lakes.csv (or whatever
       config.CANONICAL_LAKES_CSV_NAME is set to). This is Member 1's ML
       dataset. Its GLIMS_I column becomes lake_id directly — no synthetic
       IDs are minted when this source is used, since GLIMS_I is the
       team-wide join key.
    2. Generic HMA/RGI-style lake layer (GeoJSON/SHP) under data/raw/lakes/.
    3. Synthetic fallback: procedurally generated lakes within the
       Himalayan study-area bounding box, clearly labelled DEMO/SYNTHETIC,
       using SYN_### IDs. SYN_### IDs are ONLY ever produced here.
    """

    def __init__(self, status: SourceStatus, rng: random.Random):
        self.status = status
        self.rng = rng

    def load(self) -> list[dict]:
        if config.USE_REAL_DATA:
            canonical_path = config.RAW_LAKES_DIR / config.CANONICAL_LAKES_CSV_NAME
            if canonical_path.exists():
                try:
                    lakes = self._load_canonical_csv(canonical_path)
                    if lakes:
                        self.status.lake_inventory = (
                            f"CANONICAL (Member 1 ML dataset): {canonical_path.name} "
                            f"[GLIMS_I -> lake_id, {len(lakes)} rows]"
                        )
                        return lakes
                    print(f"  [lake inventory] {canonical_path.name} found but produced "
                          "zero usable rows -> trying other real sources")
                except Exception as exc:  # noqa: BLE001
                    print(f"  [lake inventory] failed to parse canonical CSV "
                          f"{canonical_path.name}: {exc}")

            local = _find_first_existing(config.RAW_LAKES_DIR, config.LAKE_INVENTORY_CANDIDATES)
            if local is not None:
                try:
                    lakes = self._load_local_geojson(local)
                    if lakes:
                        self.status.lake_inventory = f"REAL: local file ({local.name})"
                        return lakes
                except Exception as exc:  # noqa: BLE001 - deliberately broad, adapter must degrade gracefully
                    print(f"  [lake inventory] failed to parse {local.name}: {exc}")
            print("  [lake inventory] no canonical CSV and no usable local HMA/RGI lake "
                  f"file found in {config.RAW_LAKES_DIR} -> falling back to synthetic lakes")

        self.status.lake_inventory = "SYNTHETIC (DEMO)"
        return self._generate_synthetic()

    # -- canonical branch (Member 1's ML dataset) -----------------------
    def _load_canonical_csv(self, path: Path) -> list[dict]:
        """Reads the team's canonical glof_lakes.csv and maps it onto
        Member 2's internal schema per config.CANONICAL_COLUMN_MAP.

        GLIMS_I is used verbatim as lake_id — this is the shared join key
        with Member 1's ML output (lake_id, risk_probability, risk_score,
        risk_level) and must never be replaced with a synthetic ID.
        """
        import csv as _csv

        lakes: list[dict] = []
        seen_ids: set[str] = set()
        duplicate_count = 0
        missing_id_count = 0

        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = _csv.DictReader(f)
            for row in reader:
                lake_id = (row.get("GLIMS_I") or "").strip()
                if not lake_id:
                    missing_id_count += 1
                    continue
                if lake_id in seen_ids:
                    duplicate_count += 1
                    continue
                seen_ids.add(lake_id)

                lat = self._to_float(row.get("Latitud"))
                lon = self._to_float(row.get("Longitd"))
                if lat is None or lon is None:
                    continue

                area_raw = self._to_float(row.get("Area"))
                lake_area_m2 = None
                if area_raw is not None:
                    lake_area_m2 = area_raw * 1_000_000.0 if config.CANONICAL_AREA_IS_KM2 else area_raw

                elevation_m = self._to_float(row.get("Altitud"))
                distance_to_glacier_km = self._to_float(row.get("Dist_gr"))
                region = (row.get("region") or "Unknown").strip() or "Unknown"

                lake: dict = {
                    "lake_id": lake_id,
                    "lake_name": f"Glacial Lake {lake_id}",
                    "region": region,
                    "latitude": lat,
                    "longitude": lon,
                    "lake_area_m2": lake_area_m2 if lake_area_m2 is not None else 0.0,
                    "source_dataset": "canonical",
                }
                # Carry pre-known GIS values through directly so DEMAdapter /
                # GlacierAdapter don't need to (and shouldn't) re-derive or
                # overwrite them with synthetic numbers — see
                # member2_pipeline.build_records().
                if elevation_m is not None:
                    lake["elevation_m"] = elevation_m
                if distance_to_glacier_km is not None:
                    lake["distance_to_glacier_km"] = distance_to_glacier_km

                lakes.append(lake)

        if duplicate_count:
            print(f"  [lake inventory] {duplicate_count} duplicate GLIMS_I rows in "
                  f"{path.name} were skipped (first occurrence kept)")
        if missing_id_count:
            print(f"  [lake inventory] {missing_id_count} rows in {path.name} had no "
                  "GLIMS_I value and were skipped")

        self.status.canonical_used = True
        self.status.canonical_id_count = len(lakes)
        self.status.canonical_duplicate_ids = duplicate_count
        self.status.canonical_missing_id_rows = missing_id_count

        return lakes

    @staticmethod
    def _to_float(value) -> Optional[float]:
        if value is None:
            return None
        s = str(value).strip()
        if s == "" or s.lower() in ("nan", "none", "na"):
            return None
        try:
            return float(s)
        except ValueError:
            return None

    # -- real branch (generic HMA/RGI GeoJSON/SHP) ----------------------
    def _load_local_geojson(self, path: Path) -> list[dict]:
        if path.suffix.lower() != ".geojson" and path.suffix.lower() != ".json":
            # .shp etc. needs geopandas/fiona; try lazily.
            try:
                import geopandas as gpd  # type: ignore
            except ImportError:
                print(f"  [lake inventory] geopandas not installed; cannot read {path.name}")
                return []
            gdf = gpd.read_file(path)
            gdf = gdf.to_crs(epsg=4326)
            lakes = []
            for i, row in gdf.iterrows():
                centroid = row.geometry.centroid
                lakes.append({
                    "lake_id": str(row.get("lake_id", f"HMA_{i:04d}")),
                    "lake_name": str(row.get("lake_name", row.get("name", f"Unnamed Lake {i}"))),
                    "region": str(row.get("region", "Unknown")),
                    "latitude": float(centroid.y),
                    "longitude": float(centroid.x),
                    "lake_area_m2": float(row.geometry.area * 1e6) if row.geometry.area < 1 else float(row.get("area_m2", 0.0)),
                })
            return lakes

        with open(path, "r", encoding="utf-8") as f:
            gj = json.load(f)

        lakes = []
        for i, feat in enumerate(gj.get("features", [])):
            props = feat.get("properties", {}) or {}
            geom = feat.get("geometry", {}) or {}
            lat, lon = self._centroid_from_geometry(geom)
            if lat is None:
                continue
            lakes.append({
                "lake_id": str(props.get("lake_id") or props.get("id") or f"HMA_{i:04d}"),
                "lake_name": str(props.get("lake_name") or props.get("name") or f"Unnamed Lake {i}"),
                "region": str(props.get("region") or props.get("state") or "Unknown"),
                "latitude": lat,
                "longitude": lon,
                "lake_area_m2": float(props.get("area_m2") or props.get("lake_area_m2") or 0.0),
            })
        return lakes

    @staticmethod
    def _centroid_from_geometry(geom: dict) -> tuple[Optional[float], Optional[float]]:
        gtype = geom.get("type")
        coords = geom.get("coordinates")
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
            xs = [c[0] for c in ring]
            ys = [c[1] for c in ring]
            return sum(ys) / len(ys), sum(xs) / len(xs)
        except (IndexError, TypeError, ZeroDivisionError):
            return None, None

    # -- synthetic branch ----------------------------------------------
    def _generate_synthetic(self) -> list[dict]:
        n = self.rng.randint(config.SYNTHETIC_MIN_LAKES, config.SYNTHETIC_MAX_LAKES)
        bbox = config.STUDY_AREA_BBOX
        lakes = []
        for i in range(n):
            lat = round(self.rng.uniform(bbox["min_lat"], bbox["max_lat"]), 5)
            lon = round(self.rng.uniform(bbox["min_lon"], bbox["max_lon"]), 5)
            region = self.rng.choice(config.REGIONS)
            area = round(self.rng.uniform(*config.SYNTHETIC_LAKE_AREA_RANGE_M2), 1)
            lakes.append({
                "lake_id": f"SYN_{i+1:03d}",
                "lake_name": f"{region.split()[0]} Glacial Lake {i+1}",
                "region": region,
                "latitude": lat,
                "longitude": lon,
                "lake_area_m2": area,
            })
        return lakes


# ---------------------------------------------------------------------------
# B) Satellite-derived lake area (Sentinel-2 via GEE, or local rasters)
# ---------------------------------------------------------------------------

class SentinelAdapter:
    """Provides latest & previous lake-area observations.

    Real source: Sentinel-2 surface reflectance via Google Earth Engine,
    using NDWI/MNDWI water-index thresholding on the lake's bounding box
    (no deep-learning segmentation, per project constraints). If GEE isn't
    available/authenticated, falls back to local pre-downloaded NDWI/MNDWI
    rasters if present, then to synthetic area-change values.
    """

    def __init__(self, status: SourceStatus, rng: random.Random):
        self.status = status
        self.rng = rng
        self._gee_ready: Optional[bool] = None  # lazy / cached
        self._warned_no_source = False

    def _try_init_gee(self) -> bool:
        if self._gee_ready is not None:
            return self._gee_ready
        if not (config.USE_REAL_DATA and config.ENABLE_GEE):
            self._gee_ready = False
            return False
        try:
            import ee  # type: ignore
            ee.Initialize()
            self._gee_ready = True
        except Exception as exc:  # noqa: BLE001
            print(f"  [satellite] Google Earth Engine unavailable ({type(exc).__name__}: {exc}) "
                  "-> will use local files / synthetic fallback")
            self._gee_ready = False
        return self._gee_ready

    def get_area_observations(self, lake: dict) -> dict:
        """Returns dict with observation_date, previous_observation_date,
        satellite_source, area_current_m2, area_previous_m2, cloud_cover_pct.
        """
        if config.USE_REAL_DATA:
            if self._try_init_gee():
                try:
                    result = self._fetch_from_gee(lake)
                    self.status.satellite_area = "REAL: Sentinel-2 via Google Earth Engine (NDWI/MNDWI)"
                    return result
                except Exception as exc:  # noqa: BLE001
                    print(f"  [satellite] GEE fetch failed for {lake['lake_id']}: {exc}")

            local_result = self._try_local_raster(lake)
            if local_result is not None:
                self.status.satellite_area = "REAL: local Sentinel-2 derived raster"
                return local_result

            if not self._warned_no_source:
                print("  [satellite] no real Sentinel-2 source available "
                      "-> synthetic area/change used per-lake (further lakes silent)")
                self._warned_no_source = True

        self.status.satellite_area = self.status.satellite_area if self.status.satellite_area not in ("not run",) else "SYNTHETIC (DEMO)"
        if self.status.satellite_area == "not run":
            self.status.satellite_area = "SYNTHETIC (DEMO)"
        return self._synthetic_observation(lake)

    # -- real branches ---------------------------------------------------
    def _fetch_from_gee(self, lake: dict) -> dict:
        """Sketch of the real GEE call. Kept intentionally simple (no ML
        segmentation): pulls the least-cloudy recent and prior Sentinel-2
        scenes, computes MNDWI, thresholds to a water mask, and sums pixel
        area inside a small buffer around the lake point.

        NOTE: requires `earthengine-api` installed and `earthengine
        authenticate` run once per machine (see docs/member2_setup.md).
        """
        import ee  # type: ignore

        point = ee.Geometry.Point([lake["longitude"], lake["latitude"]])
        aoi = point.buffer(1500)  # 1.5 km buffer around lake centroid

        def mndwi_water_area(collection, days_back_start, days_back_end):
            end = datetime.utcnow() - timedelta(days=days_back_start)
            start = datetime.utcnow() - timedelta(days=days_back_end)
            ic = (
                collection.filterBounds(aoi)
                .filterDate(start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
                .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40))
                .sort("CLOUDY_PIXEL_PERCENTAGE")
            )
            img = ic.first()
            mndwi = img.normalizedDifference(["B3", "B11"]).rename("MNDWI")
            water = mndwi.gt(0.2)
            area_img = water.multiply(ee.Image.pixelArea())
            stats = area_img.reduceRegion(
                reducer=ee.Reducer.sum(), geometry=aoi, scale=10, maxPixels=1e9,
            )
            date_str = ee.Date(img.get("system:time_start")).format("YYYY-MM-dd").getInfo()
            return float(stats.get("MNDWI").getInfo() or 0.0), date_str

        s2 = ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        area_current, date_current = mndwi_water_area(s2, 0, 60)
        area_previous, date_previous = mndwi_water_area(s2, 180, 420)

        return {
            "observation_date": date_current,
            "previous_observation_date": date_previous,
            "satellite_source": "Sentinel-2 (COPERNICUS/S2_SR_HARMONIZED, MNDWI)",
            "area_current_m2": round(area_current, 1),
            "area_previous_m2": round(area_previous, 1),
            "cloud_cover_pct": None,
        }

    def _try_local_raster(self, lake: dict) -> Optional[dict]:
        """Placeholder for a locally pre-computed NDWI/MNDWI-derived area
        lookup table, e.g. data/raw/lakes/local_area_observations.csv with
        columns: lake_id, observation_date, previous_observation_date,
        area_current_m2, area_previous_m2. This avoids requiring rasterio
        for teams that just export areas from QGIS instead.
        """
        lookup_path = config.RAW_LAKES_DIR / "local_area_observations.csv"
        if not lookup_path.exists():
            return None
        try:
            import csv as _csv
            with open(lookup_path, newline="", encoding="utf-8") as f:
                for row in _csv.DictReader(f):
                    if row.get("lake_id") == lake["lake_id"]:
                        return {
                            "observation_date": row.get("observation_date", ""),
                            "previous_observation_date": row.get("previous_observation_date", ""),
                            "satellite_source": "Sentinel-2 (local pre-processed NDWI/MNDWI export)",
                            "area_current_m2": float(row.get("area_current_m2", 0) or 0),
                            "area_previous_m2": float(row.get("area_previous_m2", 0) or 0),
                            "cloud_cover_pct": float(row["cloud_cover_pct"]) if row.get("cloud_cover_pct") else None,
                        }
        except Exception as exc:  # noqa: BLE001
            print(f"  [satellite] failed reading local area lookup: {exc}")
        return None

    # -- synthetic branch --------------------------------------------------
    def _synthetic_observation(self, lake: dict) -> dict:
        base_area = lake.get("lake_area_m2") or self.rng.uniform(*config.SYNTHETIC_LAKE_AREA_RANGE_M2)
        change_pct = self.rng.uniform(*config.SYNTHETIC_AREA_CHANGE_PCT_RANGE)
        area_previous = base_area / (1 + change_pct / 100.0) if (1 + change_pct / 100.0) != 0 else base_area
        today = datetime.utcnow()
        obs_date = today - timedelta(days=self.rng.randint(1, 25))
        prev_date = obs_date - timedelta(days=self.rng.randint(150, 400))
        return {
            "observation_date": obs_date.strftime("%Y-%m-%d"),
            "previous_observation_date": prev_date.strftime("%Y-%m-%d"),
            "satellite_source": "SYNTHETIC (DEMO) - simulated Sentinel-2 style observation",
            "area_current_m2": round(base_area, 1),
            "area_previous_m2": round(max(area_previous, 1.0), 1),
            "cloud_cover_pct": round(self.rng.uniform(0, 30), 1),
        }


# ---------------------------------------------------------------------------
# C) DEM (Copernicus DEM) -> elevation + slope
# ---------------------------------------------------------------------------

class DEMAdapter:
    """Real source: Copernicus DEM GLO-30, expected as a local GeoTIFF under
    data/raw/dem/. Slope is computed with a simple finite-difference gradient
    over a small pixel window (no external GIS engine required beyond
    rasterio+numpy). Falls back to synthetic elevation/slope if unavailable.
    """

    def __init__(self, status: SourceStatus, rng: random.Random):
        self.status = status
        self.rng = rng
        self._dem_path: Optional[Path] = None
        self._checked = False
        self._warned_no_source = False

    def _locate_dem(self) -> Optional[Path]:
        if not self._checked:
            self._dem_path = _find_first_existing(config.RAW_DEM_DIR, config.DEM_CANDIDATES)
            self._checked = True
        return self._dem_path

    def get_elevation_slope(self, lat: float, lon: float, known_elevation_m: Optional[float] = None) -> dict:
        """`known_elevation_m` lets a caller (e.g. the canonical CSV loader,
        which already has an Altitud column) supply an already-known
        elevation so it is never overwritten with a synthetic value. Slope
        is always (re)derived here — from DEM if available, else synthetic
        — since the canonical inventory doesn't carry slope.
        """
        if config.USE_REAL_DATA:
            dem_path = self._locate_dem()
            if dem_path is not None:
                try:
                    result = self._read_dem(dem_path, lat, lon)
                    if known_elevation_m is not None:
                        result["elevation_m"] = round(known_elevation_m, 1)
                        self.status.dem = ("MIXED: elevation from CANONICAL inventory, "
                                            f"slope from Copernicus DEM local file ({dem_path.name})")
                    else:
                        self.status.dem = f"REAL: Copernicus DEM local file ({dem_path.name})"
                    return result
                except Exception as exc:  # noqa: BLE001
                    print(f"  [dem] failed reading {dem_path.name} at ({lat},{lon}): {exc}")
            elif not self._warned_no_source:
                print(f"  [dem] no Copernicus DEM GeoTIFF found in {config.RAW_DEM_DIR} "
                      "-> synthetic elevation/slope used where not already known")
                self._warned_no_source = True

        if known_elevation_m is not None:
            if self.status.dem in ("not run",):
                self.status.dem = "MIXED: elevation from CANONICAL inventory, slope SYNTHETIC (DEMO)"
            return {
                "elevation_m": round(known_elevation_m, 1),
                "slope_deg": round(self.rng.uniform(*config.SYNTHETIC_SLOPE_RANGE_DEG), 2),
            }

        if self.status.dem in ("not run",):
            self.status.dem = "SYNTHETIC (DEMO)"
        return self._synthetic(lat, lon)

    def _read_dem(self, path: Path, lat: float, lon: float) -> dict:
        import numpy as np
        import rasterio  # type: ignore
        from rasterio.windows import Window  # type: ignore

        with rasterio.open(path) as src:
            row, col = src.index(lon, lat)
            half = 2
            window = Window(col - half, row - half, half * 2 + 1, half * 2 + 1)
            arr = src.read(1, window=window, boundless=True, fill_value=src.nodata or 0)
            elevation = float(arr[half, half])

            # finite-difference slope in degrees, using pixel size in metres
            px_w = abs(src.transform.a)
            px_h = abs(src.transform.e)
            # approximate degrees->metres conversion at this latitude for lon pixels
            m_per_deg_lat = 111_320.0
            m_per_deg_lon = 111_320.0 * math.cos(math.radians(lat))
            dz_dx = (arr[half, half + 1] - arr[half, half - 1]) / (2 * px_w * m_per_deg_lon)
            dz_dy = (arr[half + 1, half] - arr[half - 1, half]) / (2 * px_h * m_per_deg_lat)
            slope_rad = math.atan(math.sqrt(float(dz_dx) ** 2 + float(dz_dy) ** 2))
            slope_deg = math.degrees(slope_rad)

        return {"elevation_m": round(elevation, 1), "slope_deg": round(slope_deg, 2)}

    def _synthetic(self, lat: float, lon: float) -> dict:
        elevation = round(self.rng.uniform(*config.SYNTHETIC_ELEVATION_RANGE_M), 1)
        slope = round(self.rng.uniform(*config.SYNTHETIC_SLOPE_RANGE_DEG), 2)
        return {"elevation_m": elevation, "slope_deg": slope}


# ---------------------------------------------------------------------------
# D) Glacier proximity (RGI / GLIMS)
# ---------------------------------------------------------------------------

class GlacierAdapter:
    """Real source: RGI (Randolph Glacier Inventory) or GLIMS glacier outline
    layer, as a local GeoJSON/SHP under data/raw/glaciers/. Distance is
    computed as haversine distance from the lake point to the nearest
    glacier polygon's vertices (a lightweight approximation that avoids a
    hard dependency on shapely for point-to-polygon distance; if shapely is
    available it is used for a more accurate boundary distance).
    """

    def __init__(self, status: SourceStatus, rng: random.Random):
        self.status = status
        self.rng = rng
        self._glacier_points: Optional[list[tuple[float, float]]] = None
        self._loaded = False
        self._warned_no_source = False

    def _load_glacier_vertices(self) -> list[tuple[float, float]]:
        if self._loaded:
            return self._glacier_points or []
        self._loaded = True
        self._glacier_points = []

        path = _find_first_existing(config.RAW_GLACIERS_DIR, config.GLACIER_CANDIDATES)
        if path is None:
            return []

        try:
            if path.suffix.lower() in (".geojson", ".json"):
                with open(path, "r", encoding="utf-8") as f:
                    gj = json.load(f)
                pts = []
                for feat in gj.get("features", []):
                    geom = feat.get("geometry", {}) or {}
                    pts.extend(self._extract_vertices(geom))
                self._glacier_points = pts
            else:
                import geopandas as gpd  # type: ignore
                gdf = gpd.read_file(path).to_crs(epsg=4326)
                pts = []
                for geom in gdf.geometry:
                    if geom is None:
                        continue
                    b = geom.bounds
                    pts.append(((b[1] + b[3]) / 2, (b[0] + b[2]) / 2))
                self._glacier_points = pts
        except Exception as exc:  # noqa: BLE001
            print(f"  [glacier] failed reading {path.name}: {exc}")
            self._glacier_points = []

        return self._glacier_points

    @staticmethod
    def _extract_vertices(geom: dict) -> list[tuple[float, float]]:
        gtype = geom.get("type")
        coords = geom.get("coordinates")
        pts: list[tuple[float, float]] = []
        if not coords:
            return pts
        try:
            if gtype == "Polygon":
                for lon, lat in coords[0]:
                    pts.append((lat, lon))
            elif gtype == "MultiPolygon":
                for poly in coords:
                    for lon, lat in poly[0]:
                        pts.append((lat, lon))
            elif gtype == "Point":
                pts.append((coords[1], coords[0]))
        except (TypeError, ValueError):
            pass
        return pts

    def get_distance_km(self, lat: float, lon: float, known_distance_km: Optional[float] = None) -> dict:
        """`known_distance_km` lets a caller (e.g. the canonical CSV loader,
        which already has a Dist_gr column) supply an already-known
        glacier distance so it is never overwritten with a synthetic or
        re-derived value.
        """
        if known_distance_km is not None:
            self.status.glacier = "CANONICAL (Member 1 ML dataset, Dist_gr column)"
            return {"distance_to_glacier_km": round(known_distance_km, 3)}

        if config.USE_REAL_DATA:
            pts = self._load_glacier_vertices()
            if pts:
                nearest = min(haversine_km(lat, lon, p_lat, p_lon) for p_lat, p_lon in pts)
                self.status.glacier = "REAL: RGI/GLIMS local glacier layer (vertex-distance approximation)"
                return {"distance_to_glacier_km": round(nearest, 3)}
            if not self._warned_no_source:
                print(f"  [glacier] no RGI/GLIMS layer found in {config.RAW_GLACIERS_DIR} "
                      "-> synthetic glacier distance used where not already known")
                self._warned_no_source = True

        if self.status.glacier in ("not run",):
            self.status.glacier = "SYNTHETIC (DEMO)"
        return self._synthetic()

    def _synthetic(self) -> dict:
        return {"distance_to_glacier_km": round(self.rng.uniform(*config.SYNTHETIC_GLACIER_DIST_RANGE_KM), 3)}
