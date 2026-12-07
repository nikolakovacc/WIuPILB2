"""Pytest fixtures providing an isolated temporary SQLite database per test."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    """Return a unique temporary SQLite file path for each test."""
    return tmp_path / "test_helpdesk.db"


@pytest.fixture()
def client(db_path: Path) -> TestClient:
    """Return a TestClient bound to an isolated temporary SQLite database."""
    application = create_app(db_path)
    return TestClient(application)
