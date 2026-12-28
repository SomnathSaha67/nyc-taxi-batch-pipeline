import logging
import re
import sys
import time
from pathlib import Path
import duckdb

import config
from download import download
from load import counts, open_db, record_run, replace_month
from validate import stage

log = logging.getLogger("pipeline")

def setup_logging():
  config.LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(),
              logging.FileHandler(config.LOG_PATH, encoding="utf-8")]
  )


def run_month(db, month):
  """Process one month. Returns True on success."""
  started = time.perf_counter()
  try:
    stage(db, download(month), month)
    stats = counts(db)
    if stats["good"] == 0:   # protect the old from an empty or wrong file
      raise ValueError("no good rows, keeping the previous data")
    replace_month(db, month)
  except Exception:
    log.exception("%s FAILED, nothing was changed for this month", month)
    record_run(db, month, "failed", {}, time.perf_counter() - started)
    return False
  seconds = time.perf_counter() - started
  record_run(db, month, "ok", stats, seconds)
  log.info("%s OK rows_in=%d good=%d quarantined=%d duplicates=%d seconds=%.1f",
           month, stats["rows_in"], stats["good"], stats["quarantined"],
           stats["duplicates"], seconds)
  return True


def report(db):
  if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
  for statement in duckdb.extract_statements(Path("queries.sql").read_text("utf-8")):
    print(statement.query.strip())
    db.sql(statement.query).show(max_rows=40)


def main(args):
  months = [a for a in args if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", a)]
  if args != ["report"] and (not args or len(months) != len(args)):
    print("Use: python pipeline.py YYYY-MM [YYYY-MM ...]  |  report")
    return 2
  setup_logging()
  db = open_db()
  try:
    if args == ["report"]:
      report(db)
      return 0
    results = [run_month(db, month) for month in months]
    return 0 if all(results) else 1
  finally:
    db.close()


if __name__ == "__main__":
  sys.exit(main(sys.argv[1:]))