"""Unit tests for API client."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
import requests

from config.config import get_config
from src.api_client import APIClientError, OpenWeatherMapClient


class _MockResponse:
    def __init__(self, status_code: int, payload: dict[str, Any]):
        self.status_code = status_code
        self._payload = payload
        self.headers: dict[str, str] = {}

    def json(self) -> dict[str, Any]:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            response = requests.Response()
            response.status_code = self.status_code
            raise requests.HTTPError(response=response)


def _valid_payload() -> dict[str, Any]:
    return {
        "coord": {"lat": 40.71, "lon": -74.01},
        "main": {"temp": 20.5, "humidity": 65, "pressure": 1012},
        "wind": {"speed": 3.4},
        "weather": [{"main": "Clouds", "description": "broken clouds"}],
        "dt": 1700000000,
        "name": "New York",
        "sys": {"country": "US"},
    }


def test_fetch_current_weather_success(monkeypatch: pytest.MonkeyPatch) -> None:
    config = replace(get_config(), api_key="test-key")
    client = OpenWeatherMapClient(config=config)

    def _mock_get(*args: Any, **kwargs: Any) -> _MockResponse:
        return _MockResponse(status_code=200, payload=_valid_payload())

    monkeypatch.setattr(client._session, "get", _mock_get)  # noqa: SLF001

    result = client.fetch_current_weather(city_name="New York", country_code="US")
    assert result.city_name == "New York"
    assert result.country == "US"
    assert result.temperature_c == 20.5


def test_fetch_current_weather_http_error(monkeypatch: pytest.MonkeyPatch) -> None:
    config = replace(get_config(), api_key="test-key", request_max_retries=1)
    client = OpenWeatherMapClient(config=config)

    def _mock_get(*args: Any, **kwargs: Any) -> _MockResponse:
        return _MockResponse(status_code=500, payload={"error": "server"})

    monkeypatch.setattr(client._session, "get", _mock_get)  # noqa: SLF001

    with pytest.raises(APIClientError):
        client.fetch_current_weather(city_name="New York", country_code="US")
