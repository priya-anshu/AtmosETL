"""Run one-time health check for AtmosETL system."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.config import get_config
from src.database import DatabaseManager
from src.monitor import PipelineMonitor
from src.utils import setup_logging


def main() -> None:
    """Application entrypoint for health status check."""
    config = get_config()
    setup_logging(config.log_dir)

    db_manager = DatabaseManager(database_path=config.database_path)
    monitor = PipelineMonitor(db_manager=db_manager)
    monitor.system_health_status()
    db_manager.close()


if __name__ == "__main__":
    main()
