# NYC Taxi Batch Pipeline

A batch pipeline that loads monthly NYC yellow taxi trip files into DuckDB, checks every row, and keeps rejected rows with the reason.

## Problem and Solution

Real trip data can contain invalid values, such as negative fares or trips that end before they start. The pipeline keeps those rows out of trip reports and records why they were rejected. Reprocessing a month replaces its existing rows, preventing trips from being counted twice.

## Architecture

```mermaid
flowchart LR
    A[TLC monthly Parquet file] --> B[Download or reuse local file]
    B --> C[Read and validate rows]
    C -->|Accepted rows| D[(DuckDB trips table)]
    C -->|Rejected rows with reason| E[(DuckDB quarantine table)]
    C --> F[(DuckDB run history)]
    D --> G[SQL reports]
    E --> G
    F --> G
    C --> H[Pipeline log]
```

## Run

From the project directory, install the dependencies and process the desired months:

```powershell
python -m pip install -r requirements.txt
python pipeline.py 2026-07 2026-08 2026-09 2026-10
```

To print the saved SQL reports:

```powershell
python pipeline.py report
```

The pipeline downloads a month's Parquet file to `data/raw/` if it is not already there. The DuckDB database is saved at `data/taxi.duckdb`. Run the tests with:

```powershell
python -m pytest
```

## Technical design

| Choice | Reason |
| --- | --- |
| Parquet read directly by DuckDB | No need to load the whole file into pandas |
| One transaction per month (delete, then insert) | Re-runs are safe and a failure leaves old data in place |
| Quarantine table | Rejected rows can be inspected and counted |
| Optional columns filled with NULL | TLC adds columns over time |

## Validation rules

The first matching rule is recorded: exact duplicate, missing time, pickup outside the file's month, drop-off before pickup, distance below 0 or above 200 miles, negative fare or total, zone ID outside 1 to 265.

A month with a missing required column or no valid rows fails without replacing the existing data.

## Results

One local run over four months of real data. Times vary by machine.

| Month | Rows in | Good | Quarantined | Duplicates | Seconds |
|---|---|---|---|---|---|
| 2026-07 | 3,530,109 | 3,515,259 | 14,850 | 0 | 10.0 |
| 2026-08 | 3,336,716 | 3,322,129 | 14,587 | 7 | 8.8 |
| 2026-09 | 3,876,044 | 3,861,250 | 14,794 | 0 | 11.4 |
| 2026-10 | 4,366,094 | 4,349,547 | 16,547 | 0 | 14.8 |
| **Total** | **15,108,963** | **15,048,185** | **60,778** | **7** | **45.0** |

About 0.4% of rows were quarantined, almost all for a negative fare or total.

## Limits and caveats

- The 200 mile limit is a project choice, not a TLC rule.
- Negative amounts may be refunds or corrections; they are quarantined, not deleted.
- Missing passenger count and rate code are accepted.
- Zero-length trips are kept, but left out of the hourly duration report.
- Only exact duplicates are detected.