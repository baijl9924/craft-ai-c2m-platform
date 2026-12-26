"""Pytest fixtures providing isolated temporary SQLite databases for each test."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path):
    """Create a fresh isolated SQLite database and seeded FastAPI TestClient per test."""
    db_file = tmp_path / "test_craft_platform.db"
    database.reconfigure_database(f"sqlite:///{db_file}")
    with TestClient(app) as test_client:
        yield test_client
    database.engine.dispose()
