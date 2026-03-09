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
