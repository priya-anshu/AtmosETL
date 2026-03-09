"""Run continuous ETL scheduler."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.config import get_config
from src.api_client import OpenWeatherMapClient
from src.database import DatabaseManager
from src.etl_pipeline import WeatherETLPipeline
from src.monitor import PipelineMonitor
from src.scheduler import ETLScheduler
from src.utils import setup_logging


def main() -> None:
    """Application entrypoint for scheduler process."""
    config = get_config()
    setup_logging(config.log_dir)

    db_manager = DatabaseManager(database_path=config.database_path)
    api_client = OpenWeatherMapClient(config=config)
    pipeline = WeatherETLPipeline(db_manager=db_manager, api_client=api_client, config=config)
    monitor = PipelineMonitor(db_manager=db_manager)
    scheduler = ETLScheduler(pipeline=pipeline, monitor=monitor)
    scheduler.start(city_targets=config.city_targets)


if __name__ == "__main__":
    main()
