# Member 2 Setup Guide — Satellite/GIS Module

Himalayan Shield AI (SIH1650 — GLOF Early Warning)

This guide covers installing dependencies, running the pipeline in both
modes, preparing real datasets, optional Google Earth Engine setup, the
output files, and how Members 1/3/4 should consume them.

Tested on Windows + Python 3.14, and Linux + Python 3.12.

## 1. Installing dependencies

Minimum requirement (synthetic mode works with just this):

```bash
pip install pandas
```

Optional, only needed for the corresponding real-data source:

```bash
pip install geopandas shapely fiona     # local Shapefile/GeoJSON lake & glacier layers
pip install rasterio                    # Copernicus DEM GeoTIFF reading
pip install earthengine-api             # Sentinel-2 via Google Earth Engine
pip install xarray netCDF4              # ERA5-Land NetCDF reading (CSV extract needs none of these)
```

You do **not** need all of these — the pipeline checks what's installed and
what data files exist, and falls back to synthetic values per-field for
anything unavailable. It will never crash just because an optional library
is missing.

## 2. Running synthetic mode (default, always works)

From the project root (the folder containing `satellite/` and `data/`):

```bash
python -m satellite.member2_pipeline
```

or explicitly:

```bash
python -m satellite.member2_pipeline --synthetic
```

This generates 20–40 synthetic lakes end-to-end, offline, in a few seconds,
and writes all three output files plus a QA report to the terminal.

Reproducible seed control:

```bash
python -m satellite.member2_pipeline --synthetic --seed 7
```

## 3. Preparing real datasets

Real mode looks for local files first, in these folders (create them if they
don't exist — `config.ensure_directories()` does this automatically on run):

```
data/raw/lakes/      -> canonical team CSV (see section 3a) OR
                         HMA glacial lake inventory / RGI lake layer
                         (e.g. hma_glacial_lakes.geojson)
data/raw/dem/         -> Copernicus DEM GeoTIFF
                         (e.g. copernicus_dem.tif)
data/raw/glaciers/    -> RGI or GLIMS glacier outlines
                         (e.g. rgi_himalaya.geojson)
data/raw/weather/     -> ERA5-Land extract
                         (e.g. era5_land.csv, one row per lake_id with
                          columns: lake_id, rainfall_7d_mm, rainfall_30d_mm,
                          temp_7d_c, temp_30d_c)
```

You don't need every one of these — the pipeline reports per-source whether
it used real data or fell back to synthetic, so partial real data is fine
for a demo (e.g. canonical lake inventory + real DEM, synthetic weather).

### 3a. Team / canonical integration (recommended — this is how Member 2 and
Member 1 stay joinable)

If your team is using Member 1's canonical ML dataset
(`ml/data/raw/glof_lakes.csv`), copy or symlink it to:

```
data/raw/lakes/glof_lakes.csv
```

The pipeline **automatically detects this file** and checks it **before**
any generic HMA/RGI GeoJSON/Shapefile candidate. When it's found:

- `GLIMS_I` is used **verbatim** as `lake_id` — no `SYN_###` IDs are
  generated. This is what lets the frontend/backend later join Member 2's
  GIS features to Member 1's ML predictions on `lake_id` alone.
- `Latitud` / `Longitd` / `Area` / `Altitud` / `Dist_gr` / `region` map
  directly onto `latitude` / `longitude` / `lake_area_m2` / `elevation_m` /
  `distance_to_glacier_km` / `region`. See
  `docs/feature_dictionary.md` for the exact mapping and unit handling
  (`Area` is treated as km² by default, matching RGI/GLIMS convention — set
  `CANONICAL_AREA_UNIT=m2` if your copy is already in m²).
- Since `Altitud` and `Dist_gr` are already known, the DEM/glacier adapters
  **do not** overwrite them with synthetic or re-derived values — they only
  fill in `slope_deg` (not present in the canonical CSV), from a local DEM
  if available, else synthetic.
- Duplicate `GLIMS_I` rows and rows with a blank `GLIMS_I` are skipped and
  counted (reported in the QA output), never silently kept or given a
  fabricated ID.
- Lakes outside the old narrow Himalayan synthetic bounding box (e.g. Hindu
  Kush lakes around lat ~35.x, lon ~69–71.x) are **kept**, not dropped — see
  section 3b.

Quick test with a small sample:

```bash
# from your ml/ or wherever glof_lakes.csv lives:
cp ml/data/raw/glof_lakes.csv data/raw/lakes/glof_lakes.csv
python -m satellite.member2_pipeline --real
```

The QA report prints a dedicated "Canonical (Member 1 ML dataset)
integration" block: how many `GLIMS_I` IDs were loaded, how many duplicates/
missing IDs were skipped, and confirms no `SYN_*` IDs leaked into the run.

### 3b. Geographic scope is configurable, not a silent filter

`satellite/config.py` sets `GEO_FILTER_MODE`, default `"flag_only"`: real and
canonical records are **never dropped** for falling outside the old
synthetic-mode study area — they're only flagged in the QA report if they
also fall outside the much wider High-Mountain-Asia sanity box
(`HMA_BBOX`, roughly lat 25–40°, lon 60–100°, covering Hindu Kush through
Karakoram to the eastern Himalaya). Set `GEO_FILTER_MODE=hma_strict` to
actually drop records outside that wide box (catches genuinely broken
coordinates), or `GEO_FILTER_MODE=study_area` to restore the old narrow-bbox
drop behaviour (only recommended for synthetic-only runs).

Suggested download sources:
- **Lakes:** HMA glacial lake inventory (NSIDC) or RGI (glims.org / GLIMS
  consortium).
- **DEM:** Copernicus DEM GLO-30 (available via AWS Open Data / OpenTopography).
- **Glaciers:** RGI 7.0 (glims.org) or GLIMS glacier database.
- **Weather:** ERA5-Land via Copernicus Climate Data Store (`cdsapi`), or a
  manually exported CSV if CDS registration isn't practical in one day.

## 4. Running real-data mode

```bash
python -m satellite.member2_pipeline --real
```

or set it as the default without passing a flag every time:

```bash
export USE_REAL_DATA=true      # Linux/Mac
set USE_REAL_DATA=true         # Windows cmd
$env:USE_REAL_DATA="true"      # Windows PowerShell

python -m satellite.member2_pipeline
```

The terminal output tells you exactly which source served each field, e.g.:

```
Data sources used:
  - lake_inventory_source   : REAL: local file (hma_glacial_lakes.geojson)
  - satellite_area_source   : SYNTHETIC (DEMO)
  - dem_source              : REAL: Copernicus DEM local file (copernicus_dem.tif)
  - glacier_source          : REAL: RGI/GLIMS local glacier layer (vertex-distance approximation)
```

## 5. Optional Google Earth Engine setup (for real Sentinel-2 area)

Only needed if you want live Sentinel-2 MNDWI-derived lake area instead of a
local raster export or synthetic values.

```bash
pip install earthengine-api
earthengine authenticate
```

Follow the browser login flow once per machine; after that,
`config.ENABLE_GEE=True` (the default) lets the pipeline try GEE
automatically in real-data mode. If authentication fails or the package
isn't installed, the pipeline silently falls back to local files or
synthetic values — nothing else needs to change.

## 6. Output files

Always written to `data/`, regardless of mode:

| File | Purpose |
|---|---|
| `data/lakes_base.geojson` | Minimal point inventory (id, name, region, area, data_mode) — quick map layer / sanity check. |
| `data/lakes_features.csv` | Full per-lake feature table — this is what Member 1's ML pipeline should read. |
| `data/lakes_for_frontend.geojson` | Full feature set as GeoJSON, with the risk disclaimer baked into every feature — ready for the frontend map. |

See `docs/feature_dictionary.md` for a column-by-column description, and
`docs/methodology.md` for how each value is derived and the exact risk-score
formula.

## 7. How Member 1 / 3 / 4 consume the outputs

- **Member 1 (ML):** read `data/lakes_features.csv`. Treat `demo_risk_score`
  as one optional input feature, not the label to predict. `data_mode`
  tells you whether a row's inputs were real or synthetic, which matters
  for training-vs-demo data hygiene. When Member 2 ran in canonical mode,
  `lake_id` is exactly your `GLIMS_I` value, so you can join Member 2's
  feature table directly onto your own `glof_lakes.csv`-derived training
  data or model output on `lake_id` — no fuzzy matching needed.
- **Member 3 (backend):** `lakes_features.csv` is the canonical table to
  load into whatever storage/API layer the backend uses. Column names are
  stable per `docs/feature_dictionary.md`; new columns may be appended in
  future runs but existing ones won't be renamed without a compatibility
  shim. The backend should **join** Member 2's GIS table with Member 1's ML
  output table (`lake_id, risk_probability, risk_score, risk_level`) on
  `lake_id` — never on row position/array index, since row order isn't
  guaranteed to match between the two pipelines.
- **Member 4 (frontend):** use `data/lakes_for_frontend.geojson` directly as
  a map source — it already contains the scientific-framing disclaimer text
  in `risk_disclaimer` on every feature, so the UI doesn't need to hardcode
  it separately (though it's good practice to also show it near any GLOF
  risk visualization). This file intentionally does **not** contain
  `risk_probability` / `risk_score` / `risk_level` — those come from Member
  1's output and should be joined in in the backend or client on `lake_id`
  before rendering the final risk map.

## 8. Troubleshooting

- **"No module named 'X'"** for an optional real-data library: expected if
  you haven't installed it — the pipeline will log which real source
  couldn't be used and fall back to synthetic for that piece only.
- **All records dropped / empty output:** check that any real lake
  inventory file's coordinates are in WGS84 (EPSG:4326) and fall roughly
  within the Himalayan belt configured in `satellite/config.py`
  (`STUDY_AREA_BBOX`).
- **Want a clean re-run:** delete the three files in `data/` (they're
  overwritten each run anyway) and re-run the command from section 2 or 4.
