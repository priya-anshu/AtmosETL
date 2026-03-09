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
