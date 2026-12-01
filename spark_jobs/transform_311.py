"""Clean raw 311 JSONL and write a single JSON file for the dashboard.

Usage: spark-submit transform_311.py <input.jsonl> <output.json>
"""
import json
import os
import sys
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

# Rough NYC bounding box, drops bad/zero coordinates
LAT_MIN, LAT_MAX = 40.4, 41.0
LON_MIN, LON_MAX = -74.3, -73.6


def main(input_path, output_path):
    spark = SparkSession.builder.appName("nyc_311_transform").getOrCreate()

    df = spark.read.json(input_path)

    clean = (
        df.withColumn("lat", F.col("latitude").cast("double"))
        .withColumn("lon", F.col("longitude").cast("double"))
        .filter(F.col("lat").between(LAT_MIN, LAT_MAX))
        .filter(F.col("lon").between(LON_MIN, LON_MAX))
        .dropDuplicates(["unique_key"])
        .select(
            F.col("unique_key").alias("id"),
            F.col("created_date").alias("created"),
            F.col("closed_date").alias("closed"),
            F.coalesce(F.col("complaint_type"), F.lit("Unknown")).alias("type"),
            F.col("descriptor"),
            F.col("agency"),
            F.coalesce(F.col("borough"), F.lit("Unspecified")).alias("borough"),
            F.col("status"),
            F.col("incident_address").alias("address"),
            F.round("lat", 5).alias("lat"),
            F.round("lon", 5).alias("lon"),
        )
        .orderBy(F.col("created").desc())
    )

    rows = [r.asDict() for r in clean.collect()]
    spark.stop()

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "count": len(rows),
        "requests": rows,
    }

    # Write to a temp file then swap, so the dashboard never reads a half-written file
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    tmp_path = output_path + ".tmp"
    with open(tmp_path, "w") as f:
        json.dump(payload, f)
    os.replace(tmp_path, output_path)
    print(f"Wrote {len(rows)} requests to {output_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
