# Methodology — Member 2 Satellite/GIS Module

Himalayan Shield AI (SIH1650 — GLOF Early Warning)

## 1. Scope of this module

Member 2 is responsible for turning raw geospatial and weather data into a
clean, explainable, per-lake feature table. This module does **not** produce
the system's final GLOF prediction — that is Member 1's ML model. Member 2
produces the inputs, plus an optional transparent GIS indicator for demo
purposes.

## 2. Data sources and how each feature is derived

### 2.1 Glacial lake inventory
- **Real:** High Mountain Asia (HMA) glacial lake inventory / Randolph
  Glacier Inventory (RGI)-style lake layer, loaded from a local
  GeoJSON/Shapefile placed in `data/raw/lakes/`.
- **Synthetic fallback:** 20–40 procedurally generated lakes distributed
  across the Himalayan study-area bounding box (Himachal Pradesh,
  Uttarakhand, Sikkim, Arunachal Pradesh, Nepal border tract, Ladakh),
  clearly labelled `SYNTHETIC (DEMO)`.

### 2.2 Satellite-derived lake area
- **Real:** Sentinel-2 surface reflectance (`COPERNICUS/S2_SR_HARMONIZED`)
  via Google Earth Engine. We compute **MNDWI**
  (`(Green − SWIR) / (Green + SWIR)`), threshold it to a water mask, and sum
  pixel area within a small buffer around the lake centroid. We deliberately
  use the least-cloudy available scene in a rolling window rather than a
  single fixed date, and record which date was actually used.
  - This is a lightweight, well-established water-index method — **not** a
    deep-learning segmentation model, per the project's one-day scope
    constraint.
  - A local pre-processed CSV/raster export is also supported for teams
    without live GEE access.
- **Synthetic fallback:** simulated current/previous area values with a
  randomised percentage change, biased toward growth (lakes more often grow
  than shrink over a season) but allowing occasional shrinkage.

### 2.3 DEM — elevation & slope
- **Real:** Copernicus DEM GLO-30, loaded from a local GeoTIFF in
  `data/raw/dem/`. Elevation is read directly at the lake centroid pixel.
  Slope is computed with a simple finite-difference gradient over a 5×5
  pixel window, converted from degrees-of-latitude/longitude spacing to
  metres, then to a slope angle in degrees.
- **Synthetic fallback:** elevation and slope drawn from ranges typical of
  the high Himalaya (roughly 3,200–5,800 m elevation, 2–45° slope).

### 2.4 Glacier proximity
- **Real:** RGI/GLIMS glacier outlines, loaded from a local
  GeoJSON/Shapefile in `data/raw/glaciers/`. Distance is the haversine
  distance from the lake centroid to the nearest glacier-outline vertex —
  a lightweight approximation chosen so the module doesn't require a heavy
  computational-geometry dependency (shapely) to run; if `geopandas` is
  available it's used for reading Shapefiles, but the distance calculation
  itself stays dependency-light.
- **Synthetic fallback:** distance drawn from a plausible 0.1–15 km range.

### 2.5 Weather / reanalysis
- **Real:** ERA5-Land reanalysis, either a small local NetCDF extract (read
  with `xarray`, if installed) or a simple per-lake CSV export (no extra
  dependency required — this is the recommended path for a one-day build).
- **Synthetic fallback:** rainfall and temperature drawn from ranges typical
  of the Himalayan monsoon/winter cycle.

## 3. Feature engineering

- `lake_area_change_m2` / `lake_area_change_pct`: straightforward difference
  and percentage change between the two most recent usable observations.
  Percentage change is safer than absolute change for comparing lakes of
  very different sizes.

## 4. The GIS risk indicator (`demo_risk_score` / `demo_risk_label`)

This is a transparent, weighted linear combination — **not** a trained
model — so every number in it can be explained in a judging room:

```
score = 0.35 * normalize(area_change_pct,      range=[-10, 40])
      + 0.20 * normalize(slope_deg,            range=[0, 45])
      + 0.20 * normalize(distance_to_glacier,  range=[0, 15], inverted)
      + 0.15 * normalize(rainfall_30d_mm,      range=[0, 400])
      + 0.10 * normalize(temp_30d_c,           range=[-8, 16])
```

Each `normalize(...)` clamps the input to its range and rescales to 0–100;
`inverted` means *closer* to a glacier scores *higher* (more hazard
exposure). The weighted sum is clamped to 0–100 and bucketed into
`LOW` (0–24), `MODERATE` (25–49), `HIGH` (50–74), `SEVERE` (75–100).

**Why these weights:** area growth and slope are the two most literature-
supported near-term GLOF precursors we can compute without an ML model;
glacier proximity captures baseline exposure; recent rainfall and
temperature capture short-term forcing (heavy rain / warm spells raising
lake level or accelerating melt). These are reasonable, defensible defaults
for a rule-based demo indicator — they are intentionally not fitted to data,
since fitting them would blur the line with Member 1's ML model.

**Boundary with Member 1's ML model:** `demo_risk_score` is provided as one
candidate input feature (or an offline-demo stand-in) for Member 1's model.
It must never be presented as the system's final AI prediction. All
user-facing copy should say the final risk assessment comes from the ML
model, and this GIS indicator supports/feeds it.

## 5. Data-quality validation

Before writing any output, every record is checked for:

- Duplicate `lake_id`
- Missing or out-of-range coordinates
- Coordinates far outside the Himalayan study-area bounding box (flagged,
  not necessarily dropped, since real inventories may legitimately extend
  beyond our demo bbox)
- Implausible lake area (too small to be noise-free, or absurdly large)
- Missing required feature values (elevation, slope, glacier distance,
  weather, satellite area)

Records that fail a hard check are dropped and counted; the run's QA report
prints exactly how many records were affected by each issue type, plus
summary statistics (min/max/mean/median) for every numeric feature and the
resulting risk-label distribution.

## 6. Scientific-framing requirements (please keep this wording)

- Satellite observations are described as **"near-real-time / latest
  available satellite observation"** — never as continuous real-time data.
  Sentinel-2 revisits an area roughly every 5 days at best, and cloud cover
  further limits usable observations, so "latest available" is the accurate
  framing.
- The system as a whole provides **"AI-based GLOF risk estimation and
  early-warning decision support"** — it does not, and should not be
  described as, predicting the exact time of a GLOF event.
- The `demo_risk_score`/`demo_risk_label` produced here is explicitly a
  `DEMO_RISK` / GIS indicator, not the production AI prediction.

## 7. Deliberate scope exclusions (one-day build constraint)

Per the project's time constraint, this module intentionally does **not**
include: deep-learning image segmentation, real-time streaming ingestion,
Docker/Kubernetes packaging, a database layer, or any paid API dependency.
Everything runs from local files/synthetic data with open-source Python
libraries that are optional (not hard-required) beyond `pandas`.
