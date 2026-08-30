# Feature Dictionary — Member 2 Satellite/GIS Module

Himalayan Shield AI (SIH1650 — GLOF Early Warning)

This document describes every column produced in `data/lakes_features.csv`
and every property in `data/lakes_base.geojson` /
`data/lakes_for_frontend.geojson`, so Member 1 (ML), Member 3 (backend), and
Member 4 (frontend) know exactly what they're consuming.

All three output files are always produced, in both synthetic and real-data
mode. Check the `data_mode` / `satellite_source` / `*_source` fields to see
whether a given value is real or synthetic for that run.

## Identity fields (original / backward-compatible)

| Column | Type | Description |
|---|---|---|
| `lake_id` | string | Unique identifier for the lake (`HMA_####` for real inventory records, `SYN_###` for synthetic). |
| `lake_name` | string | Human-readable lake name. |
| `region` | string | Administrative/geographic region (e.g. Uttarakhand, Sikkim). |
| `latitude` | float | WGS84 latitude of the lake centroid. |
| `longitude` | float | WGS84 longitude of the lake centroid. |
| `lake_area_m2` | float | Baseline lake area from the inventory record, in square metres. |

## Satellite-derived observation fields (new)

| Column | Type | Description |
|---|---|---|
| `observation_date` | string (YYYY-MM-DD) | Date of the **latest usable** satellite observation. See scientific-framing note below. |
| `previous_observation_date` | string (YYYY-MM-DD) | Date of the prior usable observation used for change detection. |
| `satellite_source` | string | Which source produced the area observation (e.g. `Sentinel-2 (COPERNICUS/S2_SR_HARMONIZED, MNDWI)`, a local raster export, or `SYNTHETIC (DEMO) - ...`). |
| `area_current_m2` | float | Water-surface area at `observation_date`, derived from NDWI/MNDWI thresholding (real mode) or simulated (synthetic mode). |
| `area_previous_m2` | float | Water-surface area at `previous_observation_date`. |
| `cloud_cover_pct` | float or null | Cloud cover of the scene used, where known. |

## Engineered change features (new)

| Column | Type | Description |
|---|---|---|
| `lake_area_change_m2` | float | `area_current_m2 - area_previous_m2`. |
| `lake_area_change_pct` | float | Percentage change relative to `area_previous_m2`. Rapid positive change is a classic GLOF precursor signal. |

## Terrain features (new)

| Column | Type | Description |
|---|---|---|
| `elevation_m` | float | Elevation at the lake centroid, from Copernicus DEM GLO-30 (real) or synthetic. |
| `slope_deg` | float | Local terrain slope in degrees, computed via finite-difference gradient over the DEM (real) or synthetic. Steeper downstream slope generally implies faster, more destructive outburst flow. |

## Glacier proximity (new)

| Column | Type | Description |
|---|---|---|
| `distance_to_glacier_km` | float | Distance from the lake centroid to the nearest glacier outline vertex (RGI/GLIMS, real) or synthetic. Smaller values indicate the lake is glacier-fed / glacier-adjacent, a key GLOF hazard-exposure factor. |

## Weather / reanalysis features (new)

| Column | Type | Description |
|---|---|---|
| `rainfall_7d_mm` | float | Total precipitation over the trailing 7 days (ERA5-Land, real, or synthetic). |
| `rainfall_30d_mm` | float | Total precipitation over the trailing 30 days. |
| `temp_7d_c` | float | Mean 2m air temperature over the trailing 7 days, °C. |
| `temp_30d_c` | float | Mean 2m air temperature over the trailing 30 days, °C. Warmer recent periods accelerate glacial melt and lake inflow. |

## GIS risk indicator (new — NOT the final ML prediction)

| Column | Type | Description |
|---|---|---|
| `demo_risk_score` | float (0–100) | Explainable, rule-based weighted score combining area change, slope, glacier proximity, rainfall, and temperature. See `docs/methodology.md` for the exact formula. |
| `demo_risk_label` | string | One of `LOW`, `MODERATE`, `HIGH`, `SEVERE`, derived from `demo_risk_score`. |
| `demo_risk_components` | dict (CSV: stringified) | Per-factor contribution to the score, for explainability/debugging. |
| `risk_disclaimer` | string | Fixed disclaimer text (see below) — present in the frontend GeoJSON on every feature. |

> **This score is a GIS-only indicator, labelled `DEMO_RISK`.** It is intended
> as one candidate input feature for Member 1's ML model, or to power an
> offline demo when the ML service is unavailable. **It is not the system's
> final AI-based GLOF risk prediction.**

## Bookkeeping

| Column | Type | Description |
|---|---|---|
| `data_mode` | string | `REAL` or `SYNTHETIC` for this pipeline run. |
| `weather_source` | string | Which weather source served this lake's values. |

## Scientific-framing disclaimer (verbatim, used in frontend GeoJSON)

> "GIS risk indicator only (DEMO_RISK) — near-real-time / latest available
> satellite observation. Not a continuous real-time feed. Final AI-based
> GLOF risk estimation and early-warning decision support is produced by
> the ML model; this system does not predict the exact time of a GLOF
> event."

Please keep this wording (or something equivalent) in any UI, report, or
pitch material — see `docs/methodology.md` for why it matters.
