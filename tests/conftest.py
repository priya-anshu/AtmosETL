"""Shared pytest fixtures."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database import DatabaseManager


@pytest.fixture
def temp_db_manager(tmp_path: Path) -> DatabaseManager:
    """Create isolated sqlite DB for tests."""
    db_path = tmp_path / "test_atmosetl.db"
    manager = DatabaseManager(database_path=db_path, pool_size=2)
    yield manager
    manager.close()
