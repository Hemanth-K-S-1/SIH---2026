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
data/raw/lakes/      -> HMA glacial lake inventory or RGI lake layer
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
for a demo (e.g. real lake inventory + real DEM, synthetic weather).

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
  for training-vs-demo data hygiene.
- **Member 3 (backend):** `lakes_features.csv` is the canonical table to
  load into whatever storage/API layer the backend uses. Column names are
  stable per `docs/feature_dictionary.md`; new columns may be appended in
  future runs but existing ones won't be renamed without a compatibility
  shim.
- **Member 4 (frontend):** use `data/lakes_for_frontend.geojson` directly as
  a map source — it already contains the scientific-framing disclaimer text
  in `risk_disclaimer` on every feature, so the UI doesn't need to hardcode
  it separately (though it's good practice to also show it near any GLOF
  risk visualization).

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
