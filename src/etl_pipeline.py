"""Core ETL pipeline orchestration."""

from __future__ import annotations

from dataclasses import dataclass

from config.config import AppConfig, get_config
from src.api_client import OpenWeatherMapClient, WeatherApiResponse
from src.database import AlertRecord, DatabaseManager
from src.utils import get_logger, utc_now_iso
from src.validators import (
    DuplicateRecordError,
    WeatherDataValidator,
    WeatherValidationPayload,
)

LOGGER = get_logger(__name__)


@dataclass(frozen=True)
class ETLResult:
    """ETL run result model."""

    run_id: int
    city_name: str
    status: str
    records_loaded: int


class WeatherETLPipeline:
    """Extract-transform-validate-load workflow."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        api_client: OpenWeatherMapClient,
        config: AppConfig | None = None,
    ):
        self._db_manager = db_manager
        self._api_client = api_client
        self._config = config or get_config()
        self._validator = WeatherDataValidator()

    def run_for_city(self, city_name: str, country_code: str) -> ETLResult:
        """Execute end-to-end ETL for one city target."""
        started_at = utc_now_iso()
        run_id = self._db_manager.insert_pipeline_run(
            city_name=f"{city_name},{country_code}",
            started_at=started_at,
            status="RUNNING",
        )
        LOGGER.info("ETL run started | run_id=%s | city=%s,%s", run_id, city_name, country_code)

        try:
            extracted = self._extract(city_name=city_name, country_code=country_code)
            transformed = self._transform(extracted)
            self._validate(transformed)

            city_id = self._db_manager.upsert_city(
                name=transformed.city_name,
                country=transformed.country,
                latitude=transformed.latitude,
                longitude=transformed.longitude,
            )
            self._validator.ensure_not_duplicate(
                database_manager=self._db_manager,
                city_id=city_id,
                observed_at=transformed.observed_at,
            )

            alerts = self._generate_alerts(transformed)
            self._db_manager.insert_weather_and_alerts(
                city_name=transformed.city_name,
                country=transformed.country,
                latitude=transformed.latitude,
                longitude=transformed.longitude,
                observed_at=transformed.observed_at,
                temperature_c=transformed.temperature_c,
                humidity_percent=transformed.humidity_percent,
                pressure_hpa=transformed.pressure_hpa,
                wind_speed_mps=transformed.wind_speed_mps,
                weather_main=transformed.weather_main,
                weather_description=transformed.weather_description,
                raw_payload=transformed.raw_payload,
                alerts=alerts,
            )

            self._db_manager.update_pipeline_run(
                run_id=run_id,
                status="SUCCESS",
                finished_at=utc_now_iso(),
                records_loaded=1,
                error_message=None,
            )
            LOGGER.info("ETL run completed | run_id=%s | status=SUCCESS", run_id)
            return ETLResult(
                run_id=run_id, city_name=transformed.city_name, status="SUCCESS", records_loaded=1
            )

        except DuplicateRecordError as exc:
            LOGGER.warning("Duplicate record skipped | run_id=%s | reason=%s", run_id, str(exc))
            self._db_manager.update_pipeline_run(
                run_id=run_id,
                status="SUCCESS",
                finished_at=utc_now_iso(),
                records_loaded=0,
                error_message=str(exc),
            )
            return ETLResult(
                run_id=run_id,
                city_name=f"{city_name},{country_code}",
                status="SUCCESS",
                records_loaded=0,
            )
        except Exception as exc:
            LOGGER.error("ETL run failed | run_id=%s | error=%s", run_id, str(exc), exc_info=True)
            self._db_manager.update_pipeline_run(
                run_id=run_id,
                status="FAILED",
                finished_at=utc_now_iso(),
                records_loaded=0,
                error_message=str(exc),
            )
            raise

    def _extract(self, city_name: str, country_code: str) -> WeatherApiResponse:
        """Extract weather payload from API."""
        LOGGER.info("Extract phase started | city=%s,%s", city_name, country_code)
        return self._api_client.fetch_current_weather(city_name=city_name, country_code=country_code)

    @staticmethod
    def _transform(response: WeatherApiResponse) -> WeatherApiResponse:
        """Transform stage for future adaptation."""
        return response

    def _validate(self, response: WeatherApiResponse) -> None:
        """Validate weather values before loading."""
        payload = WeatherValidationPayload(
            city_name=response.city_name,
            country=response.country,
            observed_at=response.observed_at,
            temperature_c=response.temperature_c,
            humidity_percent=response.humidity_percent,
            pressure_hpa=response.pressure_hpa,
            wind_speed_mps=response.wind_speed_mps,
        )
        self._validator.validate_payload(payload)

    def _generate_alerts(self, response: WeatherApiResponse) -> list[AlertRecord]:
        """Generate alerts based on threshold breaches."""
        alerts: list[AlertRecord] = []

        if response.temperature_c >= self._config.alert_high_temp_c:
            alerts.append(
                AlertRecord(
                    alert_type="HIGH_TEMPERATURE",
                    severity="HIGH",
                    message=f"Temperature reached {response.temperature_c:.1f}C",
                )
            )
        if response.temperature_c <= self._config.alert_low_temp_c:
            alerts.append(
                AlertRecord(
                    alert_type="LOW_TEMPERATURE",
                    severity="HIGH",
                    message=f"Temperature dropped to {response.temperature_c:.1f}C",
                )
            )
        if response.humidity_percent >= self._config.alert_high_humidity:
            alerts.append(
                AlertRecord(
                    alert_type="HIGH_HUMIDITY",
                    severity="MEDIUM",
                    message=f"Humidity reached {response.humidity_percent:.1f}%",
                )
            )
        if response.wind_speed_mps >= self._config.alert_high_wind_speed:
            alerts.append(
                AlertRecord(
                    alert_type="HIGH_WIND",
                    severity="MEDIUM",
                    message=f"Wind speed reached {response.wind_speed_mps:.1f}m/s",
                )
            )
        return alerts
