"""REad one month's file and label every row as good (NULL) or bad (a reason)."""
import logging
import pyarrow.parquet as pq
import config

log = logging.getLogger("pipeline")


def next_month(month):
  year, number = map(int, month.split("-"))
  return f"{year + number // 12}-{number % 12 + 1:02d}"


def stage(db, path, month):
  """Create a temporary table 'staged' with all rows plus a 'reason' column."""
  found = set(pq.read_schema(path).names)
  missing = [c for c in config.REQUIRED if c not in found]
  if missing:
    raise ValueError(f"file is missing required columns: {missing}")
  extra = sorted(found - set(config.COLUMNS))
  if extra:
    log.warning("ignoring new columns: %s", extra)

  # An optional column that is absent becomes NULL (TLC adds columns over time)
  select = ", ".join(
    f'CAST({name if name in found else "NULL"} AS {kind}) AS {name}'
    for name, kind in config.COLUMNS.items()
  )
  all_columns = ", ".join(config.COLUMNS)
  start, end = f"{month}-01", f"{next_month(month)}-01"

  # copy_number > 1 means an identical row has already been seen.
  # The first matching rule wins. Equal pickup and drop-off times are kept.
  db.execute(f"""
      CREATE OR REPLACE TEMP TABLE staged AS
      SELECT {all_columns},
          CASE
              WHEN copy_number > 1 THEN 'duplicate'
              WHEN tpep_pickup_datetime IS NULL
                OR tpep_dropoff_datetime IS NULL THEN 'missing_time'
              WHEN tpep_pickup_datetime < TIMESTAMP '{start}'
                OR tpep_pickup_datetime >= TIMESTAMP '{end}' THEN 'outside_month'
              WHEN tpep_dropoff_datetime < tpep_pickup_datetime THEN 'ends_before_start'
              WHEN trip_distance IS NULL OR trip_distance < 0
                OR trip_distance > {config.MAX_MILES} THEN 'bad_distance'
              WHEN fare_amount IS NULL OR total_amount IS NULL
                OR fare_amount < 0 OR total_amount < 0 THEN 'bad_amount'
              WHEN PULocationID IS NULL OR DOLocationID IS NULL
                OR PULocationID NOT BETWEEN 1 AND {config.MAX_ZONE_ID}
                OR DOLocationID NOT BETWEEN 1 AND {config.MAX_ZONE_ID} THEN 'bad_zone'
          END AS reason
      FROM (
          SELECT *, row_number() OVER (PARTITION BY {all_columns}) AS copy_number
          FROM (SELECT {select} FROM read_parquet ('{path.as_posix()}'))
      )
""")  