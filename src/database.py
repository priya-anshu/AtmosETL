"""Database layer for SQLite schema, pooling simulation, and transactions."""

from __future__ import annotations

import json
import queue
import sqlite3
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Generator

from src.utils import get_logger

LOGGER = get_logger(__name__)


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS cities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    country TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(name, country)
);

CREATE TABLE IF NOT EXISTS weather_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city_id INTEGER NOT NULL,
    observed_at TEXT NOT NULL,
    temperature_c REAL NOT NULL,
    humidity_percent REAL NOT NULL,
    pressure_hpa REAL NOT NULL,
    wind_speed_mps REAL NOT NULL,
    weather_main TEXT NOT NULL,
    weather_description TEXT NOT NULL,
    raw_payload TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (city_id) REFERENCES cities(id) ON DELETE CASCADE,
    UNIQUE(city_id, observed_at)
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city_id INTEGER NOT NULL,
    weather_data_id INTEGER NOT NULL,
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (city_id) REFERENCES cities(id) ON DELETE CASCADE,
    FOREIGN KEY (weather_data_id) REFERENCES weather_data(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city_name TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('RUNNING', 'SUCCESS', 'FAILED')),
    started_at TEXT NOT NULL,
    finished_at TEXT,
    records_loaded INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_weather_data_timestamp ON weather_data(observed_at);
CREATE INDEX IF NOT EXISTS idx_weather_data_city_id ON weather_data(city_id);
CREATE INDEX IF NOT EXISTS idx_pipeline_runs_started_at ON pipeline_runs(started_at);
CREATE INDEX IF NOT EXISTS idx_alerts_city_id ON alerts(city_id);
"""


@dataclass(frozen=True)
class AlertRecord:
    """Alert insert payload."""

    alert_type: str
    severity: str
    message: str


class SQLiteConnectionPool:
    """Simple fixed-size SQLite connection pool simulation."""

    def __init__(self, database_path: Path, pool_size: int = 5, timeout: int = 30):
        self._database_path = database_path
        self._pool_size = pool_size
        self._timeout = timeout
        self._pool: queue.Queue[sqlite3.Connection] = queue.Queue(maxsize=pool_size)
        self._all_connections: list[sqlite3.Connection] = []
        self._lock = threading.Lock()
        self._initialize_pool()

    def _initialize_pool(self) -> None:
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(self._pool_size):
            connection = sqlite3.connect(
                self._database_path.as_posix(),
                timeout=self._timeout,
                detect_types=sqlite3.PARSE_DECLTYPES,
                check_same_thread=False,
            )
            connection.execute("PRAGMA foreign_keys = ON;")
            connection.row_factory = sqlite3.Row
            self._pool.put(connection)
            self._all_connections.append(connection)
        LOGGER.info("Initialized SQLite pool with size=%s", self._pool_size)

    @contextmanager
    def acquire(self) -> Generator[sqlite3.Connection, None, None]:
        """Acquire a connection and release it back to pool after use."""
        connection = self._pool.get()
        try:
            yield connection
        finally:
            with self._lock:
                self._pool.put(connection)

    def close_all(self) -> None:
        """Close all pooled connections."""
        with self._lock:
            while not self._pool.empty():
                self._pool.get_nowait()
            for connection in self._all_connections:
                connection.close()
            self._all_connections.clear()


class DatabaseManager:
    """Database API for AtmosETL."""

    def __init__(self, database_path: Path, pool_size: int = 5):
        self._pool = SQLiteConnectionPool(database_path=database_path, pool_size=pool_size)
        self.create_schema()

    def create_schema(self) -> None:
        """Create idempotent schema objects."""
        with self._pool.acquire() as connection:
            connection.executescript(SCHEMA_SQL)
            connection.commit()
        LOGGER.info("Schema initialized successfully")

    @contextmanager
    def transaction(self) -> Generator[sqlite3.Connection, None, None]:
        """Database transaction context."""
        with self._pool.acquire() as connection:
            try:
                connection.execute("BEGIN;")
                yield connection
                connection.commit()
            except Exception:
                connection.rollback()
                raise

    def upsert_city(
        self, name: str, country: str, latitude: float, longitude: float
    ) -> int:
        """Insert or fetch city ID."""
        with self.transaction() as connection:
            return self._upsert_city_tx(connection, name, country, latitude, longitude)

    def _upsert_city_tx(
        self,
        connection: sqlite3.Connection,
        name: str,
        country: str,
        latitude: float,
        longitude: float,
    ) -> int:
        connection.execute(
            """
            INSERT INTO cities (name, country, latitude, longitude)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(name, country) DO UPDATE SET
                latitude = excluded.latitude,
                longitude = excluded.longitude
            """,
            (name, country, latitude, longitude),
        )
        row = connection.execute(
            "SELECT id FROM cities WHERE name = ? AND country = ?",
            (name, country),
        ).fetchone()
        if row is None:
            raise RuntimeError("Failed to resolve city id after upsert")
        return int(row["id"])

    def has_weather_record(self, city_id: int, observed_at: str) -> bool:
        """Return whether weather record already exists."""
        with self._pool.acquire() as connection:
            row = connection.execute(
                "SELECT 1 FROM weather_data WHERE city_id = ? AND observed_at = ? LIMIT 1",
                (city_id, observed_at),
            ).fetchone()
            return row is not None

    def insert_pipeline_run(self, city_name: str, started_at: str, status: str) -> int:
        """Create a pipeline run row."""
        with self.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO pipeline_runs (city_name, started_at, status)
                VALUES (?, ?, ?)
                """,
                (city_name, started_at, status),
            )
            return int(cursor.lastrowid)

    def update_pipeline_run(
        self,
        run_id: int,
        status: str,
        finished_at: str,
        records_loaded: int,
        error_message: str | None = None,
    ) -> None:
        """Update status of a pipeline run row."""
        with self.transaction() as connection:
            connection.execute(
                """
                UPDATE pipeline_runs
                SET status = ?, finished_at = ?, records_loaded = ?, error_message = ?
                WHERE id = ?
                """,
                (status, finished_at, records_loaded, error_message, run_id),
            )

    def insert_weather_and_alerts(
        self,
        *,
        city_name: str,
        country: str,
        latitude: float,
        longitude: float,
        observed_at: str,
        temperature_c: float,
        humidity_percent: float,
        pressure_hpa: float,
        wind_speed_mps: float,
        weather_main: str,
        weather_description: str,
        raw_payload: dict[str, Any],
        alerts: list[AlertRecord],
    ) -> tuple[int, int]:
        """Insert weather snapshot and related alerts atomically.

        Returns:
            Tuple of (city_id, weather_data_id).
        """
        with self.transaction() as connection:
            city_id = self._upsert_city_tx(
                connection, city_name, country, latitude, longitude
            )
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO weather_data (
                    city_id,
                    observed_at,
                    temperature_c,
                    humidity_percent,
                    pressure_hpa,
                    wind_speed_mps,
                    weather_main,
                    weather_description,
                    raw_payload
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    city_id,
                    observed_at,
                    temperature_c,
                    humidity_percent,
                    pressure_hpa,
                    wind_speed_mps,
                    weather_main,
                    weather_description,
                    json.dumps(raw_payload, separators=(",", ":")),
                ),
            )

            weather_data_id = int(cursor.lastrowid)
            if weather_data_id == 0:
                row = connection.execute(
                    """
                    SELECT id FROM weather_data
                    WHERE city_id = ? AND observed_at = ?
                    """,
                    (city_id, observed_at),
                ).fetchone()
                if row is None:
                    raise RuntimeError("Failed to resolve existing weather record id")
                weather_data_id = int(row["id"])

            for alert in alerts:
                connection.execute(
                    """
                    INSERT INTO alerts (city_id, weather_data_id, alert_type, severity, message)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        city_id,
                        weather_data_id,
                        alert.alert_type,
                        alert.severity,
                        alert.message,
                    ),
                )

            return city_id, weather_data_id

    def fetch_last_successful_run(self) -> dict[str, Any] | None:
        """Get latest successful pipeline run."""
        with self._pool.acquire() as connection:
            row = connection.execute(
                """
                SELECT id, city_name, started_at, finished_at, records_loaded
                FROM pipeline_runs
                WHERE status = 'SUCCESS'
                ORDER BY finished_at DESC
                LIMIT 1
                """
            ).fetchone()
            return dict(row) if row is not None else None

    def count_failed_runs(self) -> int:
        """Count failed run records."""
        with self._pool.acquire() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS count_failed FROM pipeline_runs WHERE status = 'FAILED'"
            ).fetchone()
            return int(row["count_failed"]) if row else 0

    def count_recent_weather_records(self, hours: int = 24) -> int:
        """Count weather records within recent hour window."""
        with self._pool.acquire() as connection:
            row = connection.execute(
                """
                SELECT COUNT(*) AS record_count
                FROM weather_data
                WHERE observed_at >= datetime('now', ?)
                """,
                (f"-{hours} hours",),
            ).fetchone()
            return int(row["record_count"]) if row else 0

    def count_cities(self) -> int:
        """Count cities dimension rows."""
        with self._pool.acquire() as connection:
            row = connection.execute("SELECT COUNT(*) AS city_count FROM cities").fetchone()
            return int(row["city_count"]) if row else 0

    def check_integrity(self) -> bool:
        """Run SQLite integrity check."""
        with self._pool.acquire() as connection:
            row = connection.execute("PRAGMA integrity_check;").fetchone()
            return row is not None and str(row[0]).lower() == "ok"

    def fetch_dataframe(self, query: str) -> list[sqlite3.Row]:
        """Run a read-only query and return rows."""
        with self._pool.acquire() as connection:
            return connection.execute(query).fetchall()

    def close(self) -> None:
        """Close database resources."""
        self._pool.close_all()
