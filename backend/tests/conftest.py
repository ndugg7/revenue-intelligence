"""Pytest fixtures for Revenue Intelligence backend tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.data_gen import seed_database
from app.db import SessionLocal
from app.main import app


@pytest.fixture(scope="session")
def client() -> TestClient:
    db = SessionLocal()
    try:
        seed_database(db, force=True)
    finally:
        db.close()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def fresh_db():
    """Provide a reset synthetic database for stateful mutation tests."""
    db = SessionLocal()
    try:
        seed_database(db, force=True)
        yield db
    finally:
        db.close()
