"""Unit tests for database inserts."""

from __future__ import annotations


def test_city_and_weather_insert(temp_db_manager) -> None:  # type: ignore[no-untyped-def]
    city_id, weather_id = temp_db_manager.insert_weather_and_alerts(
        city_name="Los Angeles",
        country="US",
        latitude=34.0522,
        longitude=-118.2437,
        observed_at="2026-02-15T05:00:00+00:00",
        temperature_c=25.0,
        humidity_percent=40.0,
        pressure_hpa=1008.0,
        wind_speed_mps=2.0,
        weather_main="Clear",
        weather_description="clear sky",
        raw_payload={"ok": True},
        alerts=[],
    )

    assert city_id > 0
    assert weather_id > 0
    assert temp_db_manager.has_weather_record(city_id, "2026-02-15T05:00:00+00:00")
