"""Validation layer for weather data quality and constraints."""

from __future__ import annotations

from dataclasses import dataclass

from src.database import DatabaseManager


class DataValidationError(Exception):
    """Base data validation exception."""


class NullValueError(DataValidationError):
    """Raised when required fields are null or empty."""


class RangeValidationError(DataValidationError):
    """Raised when numeric fields are out of accepted range."""


class DuplicateRecordError(DataValidationError):
    """Raised for duplicate city + timestamp data."""


@dataclass(frozen=True)
class WeatherValidationPayload:
    """Data transfer object for validation checks."""

    city_name: str
    country: str
    observed_at: str
    temperature_c: float
    humidity_percent: float
    pressure_hpa: float
    wind_speed_mps: float


class WeatherDataValidator:
    """Validation service for weather payloads."""

    @staticmethod
    def validate_not_null(payload: WeatherValidationPayload) -> None:
        """Ensure required fields are not null or blank."""
        required_pairs = {
            "city_name": payload.city_name,
            "country": payload.country,
            "observed_at": payload.observed_at,
            "temperature_c": payload.temperature_c,
            "humidity_percent": payload.humidity_percent,
            "pressure_hpa": payload.pressure_hpa,
            "wind_speed_mps": payload.wind_speed_mps,
        }
        for key, value in required_pairs.items():
            if value is None:
                raise NullValueError(f"Null value found for {key}")
            if isinstance(value, str) and not value.strip():
                raise NullValueError(f"Empty string found for {key}")

    @staticmethod
    def validate_temperature(temperature_c: float) -> None:
        """Validate temperature sanity range."""
        if temperature_c < -90 or temperature_c > 60:
            raise RangeValidationError(f"Temperature out of range: {temperature_c}")

    @staticmethod
    def validate_humidity(humidity_percent: float) -> None:
        """Validate humidity range."""
        if humidity_percent < 0 or humidity_percent > 100:
            raise RangeValidationError(f"Humidity out of range: {humidity_percent}")

    @staticmethod
    def validate_pressure(pressure_hpa: float) -> None:
        """Validate pressure sanity range."""
        if pressure_hpa < 800 or pressure_hpa > 1100:
            raise RangeValidationError(f"Pressure out of range: {pressure_hpa}")

    @staticmethod
    def validate_wind_speed(wind_speed_mps: float) -> None:
        """Validate wind speed range."""
        if wind_speed_mps < 0 or wind_speed_mps > 150:
            raise RangeValidationError(f"Wind speed out of range: {wind_speed_mps}")

    @classmethod
    def validate_payload(cls, payload: WeatherValidationPayload) -> None:
        """Run all range and null checks."""
        cls.validate_not_null(payload)
        cls.validate_temperature(payload.temperature_c)
        cls.validate_humidity(payload.humidity_percent)
        cls.validate_pressure(payload.pressure_hpa)
        cls.validate_wind_speed(payload.wind_speed_mps)

    @staticmethod
    def ensure_not_duplicate(
        database_manager: DatabaseManager, city_id: int, observed_at: str
    ) -> None:
        """Check if record already exists for city + observation timestamp."""
        if database_manager.has_weather_record(city_id=city_id, observed_at=observed_at):
            raise DuplicateRecordError(
                f"Duplicate weather record detected for city_id={city_id}, observed_at={observed_at}"
            )
