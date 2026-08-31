# Himalayan Shield AI — Backend

FastAPI + SQLAlchemy + MySQL. Seeded from **Member 2's real GIS pipeline
output** (`lakes_features.csv`), with risk predictions from **Member 1's
real trained model** (`ml_model/`, bundled from their repo).

## Setup

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

## Database setup (MySQL Workbench)

1. Open MySQL Workbench, connect to your local server.
2. Run:
   ```sql
   CREATE SCHEMA sih;
   ```
3. Edit `.env` and set `DATABASE_URL` to match your actual username/password/port:
   ```
   DATABASE_URL=mysql+pymysql://root:yourpassword@localhost:3306/sih
   ```
   If your password has special characters (`@`, `:`, `/`, `#`, `%`), URL-encode
   them — e.g. `@` becomes `%40`.
4. Tables (`lakes`, `lake_readings`, `lake_risk`) are created automatically
   the first time you run the server, `seed.py`, or `run_ml_predictions.py`.

## Seed the database (Member 2's GIS data)

`lakes_features.csv` (Member 2's real output) is already included. Run:

```bash
python seed.py
```

This populates `lakes` and `lake_readings`, and puts a placeholder risk value
into `lake_risk` (Member 2's `demo_risk_score`, tagged `GIS_DEMO_FALLBACK`).

Whenever Member 2 re-runs their pipeline and gives you a fresh
`lakes_features.csv`, drop it in and re-run `python seed.py` — it upserts by
`lake_id`, never duplicates.

## Run the real ML predictions (Member 1's model)

```bash
python run_ml_predictions.py
```

This runs Member 1's actual trained model (`ml_model/models/glof_risk_model.pkl`)
against the canonical raw lake attributes (`ml_model/data/glof_lakes.csv`)
for every lake in your `lakes` table, and **overwrites** `lake_risk` with
`risk_source: "ML_MODEL"` — replacing the GIS placeholder from `seed.py`.

**Run seed.py first, then run_ml_predictions.py** — that order matters, since
the ML script looks up lakes that already exist in your `lakes` table.

Re-run `run_ml_predictions.py` any time Member 1 hands you an updated
`glof_risk_model.pkl` or `glof_lakes.csv` — just drop the new files into
`ml_model/models/` and `ml_model/data/` respectively.

## Run the server

```bash
uvicorn main:app --reload --port 8000
```

Visit `http://localhost:8000/docs` for interactive Swagger UI — send this
link to Member 3 (frontend).

## Endpoints

| Method | Path                        | Purpose                                            |
|--------|-----------------------------|-----------------------------------------------------|
| GET    | `/lakes`                    | All lakes + current risk (map markers)              |
| GET    | `/lakes/{lake_id}`          | Full detail: GIS features + latest risk + explanation |
| GET    | `/lakes/{lake_id}/history`  | Observation snapshots over time (charts)             |
| POST   | `/predict`                  | Quick GIS-only risk estimate (5 GIS features)        |
| GET    | `/risk/{lake_id}`           | Stored risk row for a lake                          |

## Two separate risk pipelines — know which is which

**Member 2's GIS indicator** and **Member 1's real ML model** are trained on
completely different features and are NOT interchangeable:

- Member 2's 5 GIS features (`lake_area_change_pct`, `slope_deg`,
  `distance_to_glacier_km`, `rainfall_30d_mm`, `temp_30d_c`) power the
  lightweight `/predict` endpoint and the `GIS_DEMO_FALLBACK` risk shown
  right after `seed.py`.
- Member 1's model uses ~20 raw canonical fields instead (`Area`, `Altitud`,
  `Dist_gr`, glacier mass-balance stats, basin/region categoricals) — not
  a practical shape for a live per-request API call, so it runs as the
  **batch script** `run_ml_predictions.py`, writing results straight into
  `lake_risk`.

Every risk response includes `risk_source` so the frontend/demo can tell
which pipeline produced a given number:
- `"GIS_DEMO_FALLBACK"` — Member 2's rule-based indicator, **not** the final
  AI prediction (bins: LOW/MODERATE/HIGH/SEVERE)
- `"ML_MODEL"` — Member 1's real trained model (bins: SAFE/WARNING/CRITICAL,
  with a plain-English `explanation` from their `risk_engine.py`)

**Don't drop `risk_source` in the frontend or demo pitch** — presenting the
GIS indicator as the system's final AI output would misrepresent what the
system actually does. See Member 2's `methodology.md` §6 for the full
scientific-framing rationale.

## Re-seeding when Member 2 updates their data

Their pipeline is designed to be re-run (e.g. daily during the hackathon).
Drop in a fresh `lakes_features.csv` and re-run `python seed.py` — it
upserts by `lake_id` and appends a new row to `lake_readings` each time, so
history accumulates run over run. Re-run `run_ml_predictions.py` afterward
to refresh risk scores against any new/changed lakes.

## Deploying (Railway + hosted MySQL)

1. Push this whole folder to `himalayan-shield-ai/backend/` on GitHub (make
   sure `Procfile`, `requirements.txt`, `.env.example`, and `ml_model/` are
   committed — **never commit your real `.env`**, only `.env.example`).
2. On [railway.app](https://railway.app), "New Project" → "Deploy from GitHub repo"
   → select your repo. If `backend/` isn't the repo root, set the Root
   Directory to `backend/` in the service settings.
3. In the same Railway project, "New" → "Database" → "Add MySQL". Railway
   provisions a hosted MySQL instance and gives you connection details.
4. In your backend service → "Variables", add:
   ```
   DATABASE_URL=mysql+pymysql://<user>:<password>@<host>:<port>/<database>
   ```
   Copy values from the MySQL service's "Connect" tab. Railway's own
   connection string starts with plain `mysql://` — change it to
   `mysql+pymysql://` for SQLAlchemy.
5. Railway auto-detects Python via `requirements.txt` + `Procfile`. It
   builds and deploys automatically on push.
6. Once live, run both scripts against production via Railway's CLI:
   ```
   railway run python seed.py
   railway run python run_ml_predictions.py
   ```
7. Grab the public URL Railway gives your service and confirm `<url>/docs`
   loads. Send that URL to Member 3 — it replaces `localhost:8000` in the
   frontend's API config.
8. Before final submission, tighten CORS in `main.py` from
   `allow_origins=["*"]` to the frontend's actual deployed URL.
