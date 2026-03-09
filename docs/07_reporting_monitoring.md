# Reporting and Monitoring

## Reports Generated (`src/reporter.py`)
- Highest average temperature by city
- 30-day temperature trend
- Humidity and temperature correlation summary
- Extreme weather detection
- Hourly peak temperature analysis

## Report Outputs
- Timestamped CSV files in `reports/`
- Text summary file in `reports/`
- Console summary via logger

## Monitoring Checks (`src/monitor.py`)
- Last successful run presence
- Data coverage percentage
- SQLite integrity check
- Failed run count
- Final health status (`HEALTHY`, `DEGRADED`, `WARNING`, `CRITICAL`)

## Operations Scripts
- `python scripts/run_reports.py`
- `python scripts/run_monitor.py`
- `python scripts/run_scheduler.py`
