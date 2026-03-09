# AtmosETL - Production-Grade Weather Data Engineering Pipeline

## Phase 1 - Project Initialization

### Conda Setup Commands

```powershell
conda create -n atmosetl_env python=3.11 -y
conda activate atmosetl_env
pip install requests pandas python-dotenv schedule pytest
pip freeze > requirements.txt
```

Notes:
- `sqlite3`, `logging`, and `typing` are part of Python standard library and are used directly in this project.

## Project Structure

```text
AtmosETL/
|
|-- README.md                  # Project setup and operational guide
|-- requirements.txt           # Pinned Python dependencies
|-- .env.example               # Environment variable template
|-- config/
|   |-- config.py              # Centralized runtime configuration loader
|-- src/
|   |-- __init__.py            # Package marker
|   |-- database.py            # SQLite schema, pool simulation, and data access layer
|   |-- api_client.py          # OpenWeatherMap client with retries and response parsing
|   |-- validators.py          # Data validation and quality guardrails
|   |-- etl_pipeline.py        # Core ETL orchestration
|   |-- scheduler.py           # Hourly scheduling and crash recovery
|   |-- reporter.py            # Analytical queries and report exports
|   |-- monitor.py             # Health checks and pipeline monitoring
|   |-- utils.py               # Shared logging and time utilities
|-- database/                  # SQLite database files
|-- logs/                      # Application and error logs
|-- reports/                   # Generated analytical report files
|-- tests/                     # Pytest unit test suite
|-- scripts/                   # Entrypoints for run, schedule, report, and monitor tasks
|-- docs/                      # Submission-ready technical documentation
```

## Quick Start

1. Copy `.env.example` to `.env` and populate values.
2. Run one-time ETL:
   - `python scripts/run_etl.py`
3. Run scheduler:
   - `python scripts/run_scheduler.py`
4. Generate reports:
   - `python scripts/run_reports.py`
5. Run health checks:
   - `python scripts/run_monitor.py`
6. Execute tests:
   - `pytest -q`

## Documentation

- `docs/01_project_overview.md`
- `docs/02_setup_installation.md`
- `docs/03_architecture_overview.md`
- `docs/04_api_integration_guide.md`
- `docs/05_database_schema.md`
- `docs/06_etl_workflow.md`
- `docs/07_reporting_monitoring.md`
- `docs/08_troubleshooting.md`
- `docs/09_deployment_guide.md`
- `docs/10_submission_checklist.md`
