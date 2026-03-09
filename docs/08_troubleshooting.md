# Troubleshooting Guide

## 1) `EnvironmentNameNotFound`
Cause:
- Conda env not created.

Fix:
```powershell
conda create -n atmosetl_env python=3.11 -y
conda activate atmosetl_env
```

## 2) API key errors
Symptoms:
- API client fails early.

Fix:
- Ensure `.env` exists.
- Set `OPENWEATHER_API_KEY` correctly.

## 3) Duplicate record warnings
Symptoms:
- `Duplicate record skipped` log entries.

Explanation:
- Expected when API returns same `observed_at` for a city and data already exists.

## 4) Scheduler appears idle
Symptoms:
- Only heartbeat logs visible.

Explanation:
- ETL is hourly by design.
- Heartbeat is every 5 minutes.

## 5) Report files not generated
Checks:
- Run `python scripts/run_reports.py`.
- Verify DB contains weather records.
- Confirm `REPORT_DIR` path in `.env`.

## 6) Integrity check fails
Actions:
- Stop scheduler.
- Backup current DB.
- Recreate DB from schema and rerun ETL.
