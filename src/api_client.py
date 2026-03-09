"""OpenWeatherMap API client with retries and structured responses."""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import requests

from config.config import AppConfig, get_config
from src.utils import get_logger

LOGGER = get_logger(__name__)


class APIClientError(Exception):
    """Base API client exception."""


class APIRateLimitError(APIClientError):
    """Raised when rate limits persist after retries."""


class APIStructureError(APIClientError):
    """Raised when API response format is invalid."""


@dataclass(frozen=True)
class WeatherApiResponse:
    """Normalized weather API response."""

    city_name: str
    country: str
    latitude: float
    longitude: float
    observed_at: str
    weather_main: str
    weather_description: str
    temperature_c: float
    humidity_percent: float
    pressure_hpa: float
    wind_speed_mps: float
    raw_payload: dict[str, Any]


class OpenWeatherMapClient:
    """HTTP client for OpenWeatherMap current weather endpoint."""

    def __init__(self, config: AppConfig | None = None):
        self._config = config or get_config()
        self._session = requests.Session()
        if not self._config.api_key:
            raise APIClientError(
                "OPENWEATHER_API_KEY is missing. Add it to environment variables."
            )

    def fetch_current_weather(
        self, city_name: str, country_code: str | None = None
    ) -> WeatherApiResponse:
        """Fetch and parse current weather for a city."""
        query_value = city_name if not country_code else f"{city_name},{country_code}"
        params = {
            "q": query_value,
            "appid": self._config.api_key,
            "units": self._config.units,
        }
        attempts = self._config.request_max_retries

        for attempt in range(1, attempts + 1):
            try:
                response = self._session.get(
                    self._config.base_url,
                    params=params,
                    timeout=self._config.request_timeout_seconds,
                )

                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", "1"))
                    LOGGER.warning(
                        "Rate limited by API on attempt %s/%s. Sleeping %s seconds.",
                        attempt,
                        attempts,
                        retry_after,
                    )
                    time.sleep(retry_after)
                    if attempt == attempts:
                        raise APIRateLimitError("Rate limit exceeded after max retries")
                    continue

                response.raise_for_status()
                payload: dict[str, Any] = response.json()
                self._validate_payload_shape(payload)
                return self._to_response(payload)

            except requests.Timeout as exc:
                LOGGER.warning("Timeout while calling weather API (attempt %s/%s)", attempt, attempts)
                if attempt == attempts:
                    raise APIClientError("API request timed out after retries") from exc
                time.sleep(self._config.request_retry_backoff_seconds * attempt)
            except requests.HTTPError as exc:
                status = exc.response.status_code if exc.response else "unknown"
                LOGGER.error(
                    "HTTP error from weather API (status=%s, attempt=%s/%s)",
                    status,
                    attempt,
                    attempts,
                )
                if attempt == attempts:
                    raise APIClientError(f"HTTP error from weather API: {status}") from exc
                time.sleep(self._config.request_retry_backoff_seconds * attempt)
            except requests.RequestException as exc:
                LOGGER.error(
                    "Transport error from weather API (attempt=%s/%s): %s",
                    attempt,
                    attempts,
                    str(exc),
                )
                if attempt == attempts:
                    raise APIClientError("Transport error from weather API after retries") from exc
                time.sleep(self._config.request_retry_backoff_seconds * attempt)

        raise APIClientError("Unexpected API retry exhaustion")

    @staticmethod
    def _validate_payload_shape(payload: dict[str, Any]) -> None:
        """Validate required fields in API response JSON."""
        required_keys = ("coord", "main", "wind", "weather", "dt", "name", "sys")
        missing = [key for key in required_keys if key not in payload]
        if missing:
            raise APIStructureError(f"Missing required keys in response: {missing}")
        if not isinstance(payload.get("weather"), list) or not payload["weather"]:
            raise APIStructureError("Invalid 'weather' field format")

    @staticmethod
    def _to_response(payload: dict[str, Any]) -> WeatherApiResponse:
        """Map raw API payload into normalized dataclass."""
        observed_at = datetime.fromtimestamp(
            int(payload["dt"]), tz=timezone.utc
        ).isoformat()

        weather = payload["weather"][0]
        return WeatherApiResponse(
            city_name=str(payload["name"]),
            country=str(payload["sys"].get("country", "XX")),
            latitude=float(payload["coord"]["lat"]),
            longitude=float(payload["coord"]["lon"]),
            observed_at=observed_at,
            weather_main=str(weather.get("main", "")),
            weather_description=str(weather.get("description", "")),
            temperature_c=float(payload["main"]["temp"]),
            humidity_percent=float(payload["main"]["humidity"]),
            pressure_hpa=float(payload["main"]["pressure"]),
            wind_speed_mps=float(payload["wind"].get("speed", 0.0)),
            raw_payload=payload,
        )
