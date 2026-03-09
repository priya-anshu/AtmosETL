"""Pipeline monitoring and health checks."""

from __future__ import annotations

from dataclasses import dataclass

from src.database import DatabaseManager
from src.utils import get_logger

LOGGER = get_logger(__name__)


@dataclass(frozen=True)
class HealthStatus:
    """System health response payload."""

    status: str
    last_successful_run_exists: bool
    data_coverage_percent: float
    db_integrity_ok: bool
    failed_runs: int


class PipelineMonitor:
    """Monitoring utilities for ETL runtime and DB health."""

    def __init__(self, db_manager: DatabaseManager):
        self._db_manager = db_manager

    def check_last_successful_run(self) -> dict[str, bool | str | None]:
        """Return metadata for last successful run."""
        row = self._db_manager.fetch_last_successful_run()
        if row is None:
            return {"exists": False, "finished_at": None, "city_name": None}
        return {
            "exists": True,
            "finished_at": str(row.get("finished_at")),
            "city_name": str(row.get("city_name")),
        }

    def calculate_data_coverage_percent(self, expected_hours: int = 24) -> float:
        """Compute coverage percentage for recent expected records."""
        city_count = self._db_manager.count_cities()
        if city_count <= 0:
            return 0.0
        observed_records = self._db_manager.count_recent_weather_records(hours=expected_hours)
        expected_records = city_count * expected_hours
        if expected_records == 0:
            return 0.0
        return min(100.0, (observed_records / expected_records) * 100.0)

    def check_db_integrity(self) -> bool:
        """Run SQLite integrity check."""
        return self._db_manager.check_integrity()

    def count_failed_runs(self) -> int:
        """Count failed runs."""
        return self._db_manager.count_failed_runs()

    def system_health_status(self) -> HealthStatus:
        """Build aggregate health status."""
        last_success = self.check_last_successful_run()["exists"]
        coverage = self.calculate_data_coverage_percent()
        integrity = self.check_db_integrity()
        failed_runs = self.count_failed_runs()

        status = "HEALTHY"
        if not integrity:
            status = "CRITICAL"
        elif not last_success or coverage < 50:
            status = "DEGRADED"
        elif failed_runs > 10:
            status = "WARNING"

        health = HealthStatus(
            status=status,
            last_successful_run_exists=bool(last_success),
            data_coverage_percent=round(coverage, 2),
            db_integrity_ok=integrity,
            failed_runs=failed_runs,
        )
        LOGGER.info(
            "Health check | status=%s | coverage=%.2f | integrity=%s | failed_runs=%s",
            health.status,
            health.data_coverage_percent,
            health.db_integrity_ok,
            health.failed_runs,
        )
        return health
