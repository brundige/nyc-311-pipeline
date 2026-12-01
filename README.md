# NYC 311 Pipeline

Pulls recent NYC 311 service requests, cleans them with Spark, and shows them on a web map.

```
NYC Open Data API ──> Airflow: extract ──> data/raw/*.jsonl
                      Airflow: transform (spark-submit) ──> dashboard/public/data/requests.json
                                                              └──> React + Leaflet map
```

| Path | What it is |
|---|---|
| `airflow/dags/nyc_311.py` | DAG `nyc_311`, runs daily: `extract` → `transform` |
| `spark_jobs/transform_311.py` | Spark job: drops rows without valid NYC coordinates, dedupes, renames columns, writes one JSON file |
| `dashboard/` | Vite + React + react-leaflet map with complaint type / borough filters |

## Run the pipeline

Requires Docker (on Windows/WSL, enable WSL integration in Docker Desktop).

```bash
docker compose up --build
```

- Airflow UI: http://localhost:8080, login `admin` / `admin` (set in `airflow/passwords.json`).
- Unpause and trigger the `nyc_311` DAG. Spark runs in local mode inside the Airflow container.
- On Linux, if the container can't write to `data/`, run `echo "AIRFLOW_UID=$(id -u)" > .env` and restart.

Settings live at the top of the DAG: `DAYS_BACK` (default 7) and `MAX_ROWS` (default 25,000).

## Run the dashboard

```bash
cd dashboard
npm install
npm run dev
```

Run `npm install` from the same OS you run `npm run dev` from (Windows or WSL). Vite's native
build tools are platform-specific, so a `node_modules` installed in WSL won't work from Windows,
and vice versa. If you switch, delete `node_modules` and reinstall.

Open http://localhost:5173. It reads `dashboard/public/data/requests.json`; refresh the page after a DAG run.

## Run the Spark job without Airflow

```bash
pip install pyspark==4.3.0   # needs Java 17 or 21
spark-submit spark_jobs/transform_311.py data/raw/<file>.jsonl dashboard/public/data/requests.json
```
