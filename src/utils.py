"""Shared utilities for logging and time helpers."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logging(log_dir: Path, level: int = logging.INFO) -> None:
    """Configure centralized logging handlers.

    Args:
        log_dir: Directory where log files should be written.
        level: Root log level.
    """
    log_dir.mkdir(parents=True, exist_ok=True)
    app_log_path = log_dir / "app.log"
    error_log_path = log_dir / "error.log"

    logger = logging.getLogger()
    logger.setLevel(level)

    if logger.handlers:
        return

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        filename=app_log_path, maxBytes=5 * 1024 * 1024, backupCount=5
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)

    error_handler = RotatingFileHandler(
        filename=error_log_path, maxBytes=5 * 1024 * 1024, backupCount=5
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(error_handler)
    logger.addHandler(console_handler)


def get_logger(module_name: str) -> logging.Logger:
    """Return a module-scoped logger."""
    return logging.getLogger(module_name)


def utc_now_iso() -> str:
    """Get current UTC timestamp in ISO8601 format."""
    return datetime.now(timezone.utc).isoformat()
