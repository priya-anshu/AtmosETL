"""Scheduled ETL execution orchestration."""

from __future__ import annotations

import time

import schedule

from src.etl_pipeline import WeatherETLPipeline
from src.monitor import PipelineMonitor
from src.utils import get_logger

LOGGER = get_logger(__name__)


class ETLScheduler:
    """Hourly ETL scheduler with heartbeat and crash recovery."""

    def __init__(self, pipeline: WeatherETLPipeline, monitor: PipelineMonitor):
        self._pipeline = pipeline
        self._monitor = monitor

    def start(self, city_targets: tuple[tuple[str, str], ...]) -> None:
        """Start scheduler loop."""
        LOGGER.info("Starting ETL scheduler")
        self._recover_if_needed(city_targets)

        etl_job = schedule.every(1).hours.do(
            self._safe_run_cycle, city_targets=city_targets
        )
        schedule.every(5).minutes.do(self._heartbeat)
        LOGGER.info("Next ETL run scheduled at %s", etl_job.next_run)

        while True:
            schedule.run_pending()
            time.sleep(1)

    def _safe_run_cycle(self, city_targets: tuple[tuple[str, str], ...]) -> None:
        """Run ETL cycle with crash-safe handling."""
        LOGGER.info("Scheduled ETL cycle started for %s cities", len(city_targets))
        for city_name, country_code in city_targets:
            try:
                self._pipeline.run_for_city(city_name=city_name, country_code=country_code)
            except Exception as exc:
                LOGGER.error(
                    "Scheduled ETL city run failed | city=%s,%s | error=%s",
                    city_name,
                    country_code,
                    str(exc),
                    exc_info=True,
                )
        LOGGER.info("Scheduled ETL cycle completed")
        for job in schedule.jobs:
            if job.job_func.func == self._safe_run_cycle:  # type: ignore[attr-defined]
                LOGGER.info("Next ETL run scheduled at %s", job.next_run)
                break

    def _recover_if_needed(self, city_targets: tuple[tuple[str, str], ...]) -> None:
        """Run immediate catch-up ETL if last successful run is missing."""
        status = self._monitor.check_last_successful_run()
        if not status["exists"]:
            LOGGER.warning("No successful run found. Triggering immediate recovery cycle.")
            self._safe_run_cycle(city_targets=city_targets)

    @staticmethod
    def _heartbeat() -> None:
        """Emit periodic heartbeat log line."""
        LOGGER.info("Scheduler heartbeat active")
