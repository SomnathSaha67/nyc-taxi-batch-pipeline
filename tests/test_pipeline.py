"""Tests use a tiny made-up file, so they run in seconds without real data."""

from datetime import datetime
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

import config
import pipeline
from load import open_db, replace_month
from validate import next_month, stage


def trip(**changes):
  row = {
    "tpep_pickup_datetime": datetime(2026, 7, 1, 10, 0),
    "tpep_dropoff_datetime": datetime(2026, 7, 1, 10, 15),
    "trip_distance": 2.0, "PULocationID": 100, "DOLocationID": 200,
    "fare_amount": 12.0, "total_amount": 18.0
  }
  row.update(changes)
  return row


ROWS = [
  trip(),                                             
  trip(),                                                    # duplicate
  trip(tpep_dropoff_datetime=datetime(2026, 7, 1, 9, 0)),    # ends_before_start
  trip(tpep_pickup_datetime=datetime(2025, 1, 1)),           # outside_month
  trip(fare_amount=-5.0),                                    # bad_amount
  trip(trip_distance=999.0),                                 # bad_distance
  trip(PULocationID=900),                                    # bad_zone
  trip(DOLocationID=900),                                    # bad_zone
  trip(tpep_dropoff_datetime=datetime(2026, 7, 1, 10, 0))    # good: zero length
]


@pytest.fixture
def setup(tmp_path, monkeypatch):
  monkeypatch.setattr(config, "RAW_DIR", tmp_path)
  path = tmp_path / "yellow_tripdata_2026-07.parquet"
  pq.write_table(pa.Table.from_pylist(ROWS), path)
  db = open_db(tmp_path / "test.duckdb")
  yield db, path
  db.close()


def total(db, table):
  return db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def test_next_month_rolls_over_the_year():
  assert next_month("2026-12") == "2027-01"


def test_bad_dropoff_zone_is_quarantined(setup):
  db, path = setup
  stage(db, path, "2026-07")
  reasons = db.execute(
    "SELECT reason FROM staged WHERE DOLocationID = 900"
  ).fetchall()
  assert reasons == [("bad_zone",)]


def test_bad_rows_are_quarantined_with_a_reason(setup):
  db, _ = setup
  assert pipeline.run_month(db, "2026-07")
  assert total(db, "trips") == 2
  reasons = {r[0] for r in db.execute("SELECT reason FROM quarantine").fetchall()}
  assert reasons == {"duplicate", "ends_before_start", "outside_month",
                     "bad_amount", "bad_distance", "bad_zone"}
  

def test_rerun_does_not_duplicate_rows(setup):
  db, _ = setup
  pipeline.run_month(db, "2026-07")
  pipeline.run_month(db, "2026-07")
  assert total(db, "trips") == 2
  assert total(db, "quarantine") == 7


def test_broken_file_keeps_old_data(setup):
  db, path = setup
  pipeline.run_month(db, "2026-07")
  path.write_bytes(b"not a parquet file")
  assert not pipeline.run_month(db, "2026-07")
  assert total(db, "trips") == 2


def test_failure_halfway_is_rolled_back(setup):
  db, path = setup
  pipeline.run_month(db, "2026-07")
  stage(db, path, "2026-07")
  db.execute("ALTER TABLE staged DROP COLUMN reason")    # makes the insert fail
  with pytest.raises(Exception):
    replace_month(db, "2026-07")                          # fails after the DELETE
  assert total(db, "trips") == 2