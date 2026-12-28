"""Settings in one place: paths, table columns and validation limits."""
from pathlib import Path

RAW_DIR = Path("data/raw")
DB_PATH = Path("data/taxi.duckdb")
LOG_PATH = Path("logs/pipeline.log")
BASE_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data"

# The columns we store, with their database types
COLUMNS = {
  "VendorID": "INTEGER",
  "tpep_pickup_datetime": "TIMESTAMP",
  "tpep_dropoff_datetime": "TIMESTAMP",
  "passenger_count": "DOUBLE",
  "trip_distance": "DOUBLE",
  "RatecodeID": "DOUBLE",
  "store_and_fwd_flag": "VARCHAR",
  "PULocationID": "INTEGER",
  "DOLocationID": "INTEGER",
  "payment_type": "BIGINT",
  "fare_amount": "DOUBLE",
  "extra": "DOUBLE",
  "mta_tax": "DOUBLE",
  "tip_amount": "DOUBLE",
  "tolls_amount": "DOUBLE",
  "improvement_surcharge": "DOUBLE",
  "total_amount": "DOUBLE",
  "congestion_surcharge": "DOUBLE",
  "Airport_fee": "DOUBLE",
  "cbd_congestion_fee": "DOUBLE",
  "request_source": "VARCHAR"
}

# Without these the rules cannot run, so the month fails
REQUIRED = [
  "tpep_pickup_datetime", "tpep_dropoff_datetime", "trip_distance",
  "PULocationID", "DOLocationID", "fare_amount", "total_amount"
]

MAX_MILES = 200        # our own limit for a believable city taxi trip
MAX_ZONE_ID = 265      # NYC taxi zones are numbered 1 to 265