"""Analytical reporting module with CSV exports."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

from src.database import DatabaseManager
from src.utils import get_logger

LOGGER = get_logger(__name__)


class WeatherReporter:
    """Generate analytical weather reports."""

    def __init__(self, db_manager: DatabaseManager, report_dir: Path):
        self._db_manager = db_manager
        self._report_dir = report_dir
        self._report_dir.mkdir(parents=True, exist_ok=True)

    def highest_average_temperature(self) -> pd.DataFrame:
        """Return city ranking by average temperature."""
        query = """
        SELECT c.name || ', ' || c.country AS city, AVG(w.temperature_c) AS avg_temperature_c
        FROM weather_data w
        JOIN cities c ON c.id = w.city_id
        GROUP BY c.id
        ORDER BY avg_temperature_c DESC
        """
        return self._read_query(query)

    def trend_30_day(self) -> pd.DataFrame:
        """Return daily temperature trend for the last 30 days."""
        query = """
        SELECT date(w.observed_at) AS day, AVG(w.temperature_c) AS avg_temperature_c
        FROM weather_data w
        WHERE w.observed_at >= datetime('now', '-30 days')
        GROUP BY date(w.observed_at)
        ORDER BY day
        """
        return self._read_query(query)

    def humidity_correlation(self) -> pd.DataFrame:
        """Return humidity and temperature aggregates by city."""
        query = """
        SELECT
            c.name || ', ' || c.country AS city,
            AVG(w.humidity_percent) AS avg_humidity_percent,
            AVG(w.temperature_c) AS avg_temperature_c
        FROM weather_data w
        JOIN cities c ON c.id = w.city_id
        GROUP BY c.id
        ORDER BY avg_humidity_percent DESC
        """
        return self._read_query(query)

    def extreme_weather_detection(self) -> pd.DataFrame:
        """Return all weather records crossing extreme thresholds."""
        query = """
        SELECT
            c.name || ', ' || c.country AS city,
            w.observed_at,
            w.temperature_c,
            w.humidity_percent,
            w.wind_speed_mps
        FROM weather_data w
        JOIN cities c ON c.id = w.city_id
        WHERE w.temperature_c >= 35
           OR w.temperature_c <= -10
           OR w.humidity_percent >= 90
           OR w.wind_speed_mps >= 20
        ORDER BY w.observed_at DESC
        """
        return self._read_query(query)

    def hourly_peak_temperature(self) -> pd.DataFrame:
        """Return hourly peak temperatures."""
        query = """
        SELECT
            strftime('%Y-%m-%d %H:00:00', w.observed_at) AS hour_bucket,
            MAX(w.temperature_c) AS peak_temperature_c
        FROM weather_data w
        GROUP BY strftime('%Y-%m-%d %H', w.observed_at)
        ORDER BY hour_bucket DESC
        """
        return self._read_query(query)

    def generate_reports(self) -> dict[str, Path]:
        """Generate timestamped CSV and summary report."""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        outputs: dict[str, Path] = {}

        report_frames = {
            "highest_average_temperature": self.highest_average_temperature(),
            "trend_30_day": self.trend_30_day(),
            "humidity_correlation": self.humidity_correlation(),
            "extreme_weather_detection": self.extreme_weather_detection(),
            "hourly_peak_temperature": self.hourly_peak_temperature(),
        }

        for report_name, frame in report_frames.items():
            path = self._report_dir / f"{report_name}_{timestamp}.csv"
            frame.to_csv(path, index=False)
            outputs[report_name] = path

        summary_path = self._report_dir / f"summary_{timestamp}.txt"
        with summary_path.open("w", encoding="utf-8") as file:
            file.write("AtmosETL Weather Report Summary\n")
            file.write(f"Generated at UTC: {timestamp}\n\n")
            for report_name, frame in report_frames.items():
                file.write(f"{report_name}: {len(frame)} rows\n")
        outputs["summary"] = summary_path

        LOGGER.info("Console summary report")
        for report_name, frame in report_frames.items():
            LOGGER.info("%s -> %s rows", report_name, len(frame))

        return outputs

    def _read_query(self, query: str) -> pd.DataFrame:
        with self._db_manager._pool.acquire() as connection:  # noqa: SLF001
            return pd.read_sql_query(query, connection)
