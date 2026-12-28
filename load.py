"""Store staged rows. A month is replaced completely or not at all."""

import duckdb
import config


def open_db(path=None):
  path = path or config.DB_PATH
  path.parent.mkdir(parents=True, exist_ok=True)
  db = duckdb.connect(str(path))
  columns = ", ".join(f"{name} {kind}" for name, kind in config.COLUMNS.items())
  db.execute(f"CREATE TABLE IF NOT EXISTS trips (source_month VARCHAR, {columns})")
  db.execute(f"CREATE TABLE IF NOT EXISTS quarantine "
             f"(source_month VARCHAR, {columns}, reason VARCHAR)")
  db.execute("""CREATE TABLE IF NOT EXISTS runs (
             finished_at TIMESTAMP, source_month VARCHAR, status VARCHAR,
             rows_in BIGINT, good BIGINT, quarantined BIGINT, duplicates BIGINT,
             seconds DOUBLE)""")
  return db


def replace_month(db, month):
  """Delete the month's old rows and insert the new ones ine one transaction."""
  columns = ", ".join(config.COLUMNS)
  db.execute("BEGIN TRANSACTION")
  try:
    db.execute("DELETE FROM trips WHERE source_month = ?", [month])
    db.execute("DELETE FROM quarantine WHERE source_month = ?", [month])
    db.execute(f"INSERT INTO trips SELECT ?, {columns} FROM staged "
               "WHERE reason IS NULL", [month])
    db.execute(f"INSERT INTO quarantine SELECT ?, {columns}, reason FROM staged "
               "WHERE reason IS NOT NULL", [month])
    db.execute("COMMIT")
  except BaseException:   # includes Ctril+C
    db.execute("ROLLBACK")
    raise


def counts(db):
  rows_in, good, duplicates = db.execute("""
      SELECT count(*),
              count(*) FILTER (WHERE reason IS NULL),
              count(*) FILTER (WHERE reason = 'duplicate')
      FROM staged""").fetchone()
  return {"rows_in": rows_in, "good": good,
          "quarantined": rows_in - good, "duplicates": duplicates}


def record_run(db, month, status, stats, seconds):
  db.execute("INSERT INTO runs VALUES (current_localtimestamp(), ?, ?, ?, ?, ?, ?, ?)",
             [month, status, stats.get("rows_in"), stats.get("good"),
              stats.get("quarantined"), stats.get("duplicates"), seconds])