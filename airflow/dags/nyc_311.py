"""NYC 311 pipeline: pull recent requests from NYC Open Data, clean them with Spark,
and write a JSON file the React dashboard loads."""
import json
import os
from datetime import datetime, timedelta

import requests
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag, task

API_URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.json"
COLUMNS = [
    "unique_key", "created_date", "closed_date", "complaint_type", "descriptor",
    "agency", "borough", "status", "incident_address", "latitude", "longitude",
]
DAYS_BACK = 7
MAX_ROWS = 25000

RAW_DIR = "/opt/airflow/data/raw"
OUTPUT_FILE = "/opt/airflow/output/requests.json"
SPARK_JOB = "/opt/airflow/spark_jobs/transform_311.py"


@dag(
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["nyc311"],
)
def nyc_311():
    @task
    def extract():
        now = datetime.now()
        since = (now - timedelta(days=DAYS_BACK)).strftime("%Y-%m-%dT00:00:00")
        params = {
            "$select": ",".join(COLUMNS),
            "$where": f"created_date >= '{since}'",
            "$order": "created_date DESC",
            "$limit": MAX_ROWS,
        }
        resp = requests.get(API_URL, params=params, timeout=300)
        resp.raise_for_status()
        rows = resp.json()
        if not rows:
            raise ValueError(f"No 311 rows returned since {since}")

        os.makedirs(RAW_DIR, exist_ok=True)
        path = f"{RAW_DIR}/311_{now:%Y%m%d_%H%M%S}.jsonl"
        with open(path, "w") as f:
            for row in rows:
                f.write(json.dumps(row) + "\n")
        print(f"Wrote {len(rows)} rows to {path}")
        return path

    raw_path = extract()

    transform = BashOperator(
        task_id="transform",
        bash_command=(
            f"spark-submit --master 'local[*]' {SPARK_JOB} "
            "{{ ti.xcom_pull(task_ids='extract') }} " + OUTPUT_FILE
        ),
    )

    raw_path >> transform


nyc_311()
