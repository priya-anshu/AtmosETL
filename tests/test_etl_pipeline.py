"""Unit tests for ETL pipeline run."""

from __future__ import annotations

from dataclasses import replace

from config.config import get_config
from src.api_client import WeatherApiResponse
from src.etl_pipeline import WeatherETLPipeline


class FakeApiClient:
    """Simple test double for API client."""

    @staticmethod
    def fetch_current_weather(city_name: str, country_code: str) -> WeatherApiResponse:
        return WeatherApiResponse(
            city_name=city_name,
            country=country_code,
            latitude=40.0,
            longitude=-74.0,
            observed_at="2026-02-15T10:00:00+00:00",
            weather_main="Clouds",
            weather_description="scattered clouds",
            temperature_c=36.0,
            humidity_percent=70.0,
            pressure_hpa=1011.0,
            wind_speed_mps=5.0,
            raw_payload={"test": "payload"},
        )


def test_etl_run_success(temp_db_manager) -> None:  # type: ignore[no-untyped-def]
    config = replace(get_config(), alert_high_temp_c=35.0)
    pipeline = WeatherETLPipeline(
        db_manager=temp_db_manager,
        api_client=FakeApiClient(),  # type: ignore[arg-type]
        config=config,
    )
    result = pipeline.run_for_city(city_name="New York", country_code="US")
    assert result.status == "SUCCESS"
    assert result.records_loaded == 1
