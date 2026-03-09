"""Run a one-time ETL cycle for configured cities."""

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
from src.utils import setup_logging


def main() -> None:
    """Application entrypoint for one-time ETL."""
    config = get_config()
    setup_logging(config.log_dir)

    db_manager = DatabaseManager(database_path=config.database_path)
    api_client = OpenWeatherMapClient(config=config)
    pipeline = WeatherETLPipeline(db_manager=db_manager, api_client=api_client, config=config)

    for city_name, country_code in config.city_targets:
        pipeline.run_for_city(city_name=city_name, country_code=country_code)

    db_manager.close()


if __name__ == "__main__":
    main()
