"""Get one month of yellow taxi data. A file that already exists is reused."""
import logging 
import urllib.request
import config

log = logging.getLogger("pipeline")


def file_name(month):
  return f"yellow_tripdata_{month}.parquet"


def download(month):
  target = config.RAW_DIR / file_name(month)
  if target.exists():
    log.info("using existing file %s", target)
    return target
  config.RAW_DIR.mkdir(parents=True, exist_ok=True)
  part = target.with_suffix(".part")
  url = f"{config.BASE_URL}/{file_name(month)}"
  log.info("downloading %s", url)
  urllib.request.urlretrieve(url, part)    # raises an error if it fails
  # Rename only after a full download, so a half file is never used
  part.replace(target)
  return target