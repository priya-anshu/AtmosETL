"""Unit tests for validation layer."""

from __future__ import annotations

import pytest

from src.validators import (
    DuplicateRecordError,
    RangeValidationError,
    WeatherDataValidator,
    WeatherValidationPayload,
)


def test_validate_payload_success() -> None:
    payload = WeatherValidationPayload(
        city_name="Chicago",
        country="US",
        observed_at="2026-02-15T00:00:00+00:00",
        temperature_c=10.0,
        humidity_percent=50.0,
        pressure_hpa=1000.0,
        wind_speed_mps=4.0,
    )
    WeatherDataValidator.validate_payload(payload)


def test_validate_payload_temperature_failure() -> None:
    payload = WeatherValidationPayload(
        city_name="Chicago",
        country="US",
        observed_at="2026-02-15T00:00:00+00:00",
        temperature_c=90.0,
        humidity_percent=50.0,
        pressure_hpa=1000.0,
        wind_speed_mps=4.0,
    )
    with pytest.raises(RangeValidationError):
        WeatherDataValidator.validate_payload(payload)


def test_duplicate_detection(temp_db_manager) -> None:  # type: ignore[no-untyped-def]
    city_id, _ = temp_db_manager.insert_weather_and_alerts(
        city_name="Chicago",
        country="US",
        latitude=41.8781,
        longitude=-87.6298,
        observed_at="2026-02-15T00:00:00+00:00",
        temperature_c=12.0,
        humidity_percent=30.0,
        pressure_hpa=1005.0,
        wind_speed_mps=3.0,
        weather_main="Clear",
        weather_description="clear sky",
        raw_payload={"sample": True},
        alerts=[],
    )

    with pytest.raises(DuplicateRecordError):
        WeatherDataValidator.ensure_not_duplicate(
            database_manager=temp_db_manager,
            city_id=city_id,
            observed_at="2026-02-15T00:00:00+00:00",
        )
