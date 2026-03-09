# AtmosETL Final Project Report
Generated: 2026-03-09 18:17:40

## Submission Status
- Status: **NOT COMPLETE**
- Checklist completed: **22**
- Checklist pending: **4**

### Pending Items
- Add screenshots to `docs/screenshots/`
- Push code to GitHub
- Add GitHub repository URL to submission form
- Export/share documentation URL (PDF/Doc/Repo docs)

---

## Source: `01_project_overview.md`

# AtmosETL Project Overview

## Objective
AtmosETL is a production-grade weather data engineering pipeline that collects real-time weather data from OpenWeatherMap, validates and transforms it, loads it into a normalized SQLite database, and provides automated reporting plus health monitoring.

## Business Goals
- Build reliable ETL automation for weather intelligence.
- Preserve historical records for trend and anomaly analysis.
- Maintain data quality through explicit validation rules.
- Provide operational visibility through logs, alerts, and health checks.

## Scope Delivered
- API extraction with retry, timeout, and error handling.
- Normalized relational schema (`cities`, `weather_data`, `alerts`, `pipeline_runs`).
- ETL orchestration with run-level tracking.
- Scheduler automation (hourly ETL + heartbeat).
- Analytics and CSV report generation.
- Pipeline monitoring and integrity checks.
- Unit tests for core modules.

## Key Technology Stack
- Python 3.11
- SQLite
- Requests
- Pandas
- python-dotenv
- schedule
- pytest


---

## Source: `02_setup_installation.md`

# Setup and Installation Guide

## Prerequisites
- Windows 11
- Conda installed (Anaconda or Miniconda)
- OpenWeatherMap API key

## Environment Setup
```powershell
conda create -n atmosetl_env python=3.11 -y
conda activate atmosetl_env
pip install -r requirements.txt
copy .env.example .env
```

## Configure Environment Variables
Edit `.env` and set:
- `OPENWEATHER_API_KEY`
- `CITY_TARGETS` (format: `City,Country;City,Country`)
- optional thresholds and path settings

## Run Commands
```powershell
python -m pytest -q
python scripts/run_etl.py
python scripts/run_reports.py
python scripts/run_monitor.py
python scripts/run_scheduler.py
```

## Expected Artifacts
- Database file: `database/atmosetl.db`
- Logs: `logs/app.log`, `logs/error.log`
- Reports: `reports/*.csv`, `reports/summary_*.txt`


---

## Source: `03_architecture_overview.md`

# Architecture Overview

## Layered Components
- `config/config.py`: loads immutable app configuration from `.env`.
- `src/api_client.py`: API transport layer and response normalization.
- `src/validators.py`: quality rules and custom validation exceptions.
- `src/database.py`: schema creation, transaction handling, data persistence.
- `src/etl_pipeline.py`: end-to-end ETL orchestration and alert generation.
- `src/scheduler.py`: recurring execution and operational heartbeat.
- `src/reporter.py`: analytical SQL queries and exports.
- `src/monitor.py`: health checks, integrity, coverage, failed run metrics.
- `src/utils.py`: centralized logging setup and common helpers.

## Runtime Flow
1. Scheduler or manual script triggers pipeline.
2. API client extracts weather payload.
3. ETL transforms and validates data.
4. Data is loaded into normalized tables transactionally.
5. Alerts and pipeline run metadata are recorded.
6. Reporter and monitor modules query stored historical data.

## Fault Tolerance
- Request timeout + retries for API calls.
- Transaction rollback on load failures.
- Separate run statuses (`RUNNING`, `SUCCESS`, `FAILED`).
- Rotating application and error logs.


---

## Source: `04_api_integration_guide.md`

# API Integration Guide

## Provider
- OpenWeatherMap Current Weather API
- Endpoint (configured): `https://api.openweathermap.org/data/2.5/weather`

## Authentication
- API key via environment variable:
  - `OPENWEATHER_API_KEY=<your_key>`

## Request Parameters
- `q`: city and country code (example: `New York,US`)
- `appid`: API key
- `units`: `metric` (default)

## Example Request
```http
GET /data/2.5/weather?q=New%20York,US&appid=***&units=metric
```

## Parsed Response Fields Used
- `coord.lat`, `coord.lon`
- `main.temp`, `main.humidity`, `main.pressure`
- `wind.speed`
- `weather[0].main`, `weather[0].description`
- `dt`, `name`, `sys.country`

## Error Handling Strategy
- Timeout handling with retries.
- HTTP error handling with retry backoff.
- Rate limit handling (`429`) using `Retry-After`.
- JSON structure checks before transformation.

## Output Contract
`WeatherApiResponse` dataclass:
- city metadata
- observed timestamp (UTC ISO8601)
- weather metrics
- normalized condition fields
- raw payload copy for auditability


---

## Source: `05_database_schema.md`

# Database Schema and Relationships

## Normalization Design
- `cities`: city dimension table.
- `weather_data`: weather fact table keyed by city + observation time.
- `alerts`: threshold breach events linked to weather records.
- `pipeline_runs`: ETL operational metadata table.

## Constraints Implemented
- Primary keys on all tables.
- Foreign keys with `ON DELETE CASCADE`.
- `NOT NULL` for required business fields.
- Composite uniqueness on `weather_data(city_id, observed_at)`.
- Status check constraint on `pipeline_runs.status`.
- Timestamp and key indexes for query performance.

## ER Diagram
```mermaid
erDiagram
    cities ||--o{ weather_data : has
    cities ||--o{ alerts : triggers
    weather_data ||--o{ alerts : creates

    cities {
      int id PK
      string name
      string country
      float latitude
      float longitude
      string created_at
    }

    weather_data {
      int id PK
      int city_id FK
      string observed_at
      float temperature_c
      float humidity_percent
      float pressure_hpa
      float wind_speed_mps
      string weather_main
      string weather_description
      string raw_payload
      string created_at
    }

    alerts {
      int id PK
      int city_id FK
      int weather_data_id FK
      string alert_type
      string severity
      string message
      string created_at
    }

    pipeline_runs {
      int id PK
      string city_name
      string status
      string started_at
      string finished_at
      int records_loaded
      string error_message
      string created_at
    }
```

## SQL Source
- Canonical schema file: `database/schema.sql`
- Runtime idempotent schema creation: `src/database.py`


---

## Source: `06_etl_workflow.md`

# ETL Workflow Explanation

## Pipeline Stages
1. Extract
   - Fetch real-time weather data using `OpenWeatherMapClient`.
2. Transform
   - Normalize payload into `WeatherApiResponse`.
3. Validate
   - Null checks
   - Temperature, humidity, pressure, wind sanity checks
   - Duplicate detection by `city_id + observed_at`
4. Load
   - Upsert city
   - Insert weather row
   - Insert generated alerts
   - Update pipeline run status

## Transaction and Failure Model
- Pipeline run row starts as `RUNNING`.
- Load operations run transactionally.
- Any failure updates run row as `FAILED`.
- Duplicate records are skipped and tracked without crashing the process.

## Alert Rules
- High temperature
- Low temperature
- High humidity
- High wind speed

Thresholds are configurable in `.env`.

## Logging Levels
- `INFO`: successful progress and lifecycle events.
- `WARNING`: duplicate skips and non-fatal anomalies.
- `ERROR`: ETL exceptions and failed execution.


---

## Source: `07_reporting_monitoring.md`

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


---

## Source: `08_troubleshooting.md`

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


---

## Source: `09_deployment_guide.md`

# Deployment and Operations Guide

## Local Production-like Run
```powershell
conda activate atmosetl_env
python scripts/run_scheduler.py
```

## Process Management Recommendation
- Run scheduler in a dedicated terminal or as a Windows Task Scheduler job.
- Redirect stdout/stderr to log files if running as background process.

## Backup Strategy
- Backup `database/atmosetl.db` daily.
- Keep `logs/` and `reports/` artifacts for audit windows.

## Maintenance Tasks
- Rotate and archive old reports monthly.
- Review failed runs from `pipeline_runs`.
- Monitor `error.log` for recurring API issues.

## Security Notes
- Never commit `.env`.
- Keep API keys only in environment variables.
- Use least-privilege file permissions for local secrets.


---

## Source: `10_submission_checklist.md`

# Submission Checklist (Month 3)

## Repository Structure
- [x] `README.md`
- [x] `requirements.txt`
- [x] `config/`
- [x] `src/`
- [x] `database/`
- [x] `tests/`
- [x] `scripts/`
- [x] `logs/`
- [x] `reports/`
- [x] `docs/`

## Technical Requirements
- [x] SQLite DB with 3+ normalized tables
- [x] API client for OpenWeatherMap
- [x] ETL with error handling and logging
- [x] Validation and quality checks
- [x] Automated scheduling
- [x] Historical analysis queries
- [x] Automated reports and alerts
- [x] Monitoring and health checks

## Testing
- [x] Unit tests present for API client
- [x] Unit tests present for validators
- [x] Unit tests present for DB insert logic
- [x] Unit tests present for ETL run

## Required Before Final Submission
- [ ] Add screenshots to `docs/screenshots/`
- [ ] Push code to GitHub
- [ ] Add GitHub repository URL to submission form
- [ ] Export/share documentation URL (PDF/Doc/Repo docs)


---

## Source: `11_submission_notes.md`

# Submission Notes Template

## GitHub Repository URL
`<paste repository link>`

## Documentation URL
`<paste Google Doc / PDF / shared docs link>`

## Remarks (Optional)
- Challenges faced:
- Extra features implemented:
- Known limitations:

## Quick Evidence List
- Test results screenshot
- ETL run screenshot
- Scheduler screenshot
- Monitor screenshot
- Reports folder screenshot
- Database tables screenshot

