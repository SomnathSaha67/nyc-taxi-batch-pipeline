# NYC Taxi Batch Pipeline

A batch pipeline that loads monthly NYC yellow taxi trip files into DuckDB, checks every row, and keeps rejected rows with the reason.

## Problem and Solution

Real trip data contains mistakes, such as negative fares or trips that end before they start. This program separates those rows before they reach any report. Running a month again replaces it, so tatls are never counted twice.

## Architecture

'''mermaid
flowchart LR
    A[TLC Parquet file] --> B[Validate with DuckDB SQL]
    B --> |good rows| C[(trips)]
    B --> |bad rows + reason| D[(quarantine)]
    C --> E[SQL reports]
    D --> E
    B --> F[(runs + log file)]
'''

## Run it

'''bash
pip install -r requirements.txt
python pipeline.py 2026-07 2026-08 2026-09 2026-10
python pipeline.py report
pytest
'''

A month's file is downloaded into 'data/raw/' if it is not already there.

## Technical design

| Choice | Reason |
| --- | --- |
| Parquet read directly by DuckDB | No need to load the whole file into pandas |
| On transaction per month (delete, then insert) | Re-runs are safe and a failure leaves old data in place |
| Quarantine table | Rejected rows can be inspected and counted |
| Optional columns filled with NULL | TLC adds columns over time |

## Validation rules

The first matching rule is recorded: exact duplicate, missing time, pickup outside the file's month, drop-off before pickup, distance below 0 or above 200 miles, negative fare or total, zone ID outside 1 to 265.

A month with a missing required column or no good rows fails and not loaded.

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