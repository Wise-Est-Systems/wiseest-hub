"""Test wiring: isolated temp DB, scheduler off, fresh tables per test."""
from __future__ import annotations

import os
import tempfile

# MUST be set before importing app.db (engine is built at import time).
_TMP = tempfile.mkdtemp(prefix="wiseest_hub_test_")
os.environ["HUB_ENABLE_SCHEDULER"] = "0"
os.environ["HUB_SCOUT_OFFLINE"] = "1"  # deterministic tests; live fetch verified separately
os.environ["HUB_DB_URL"] = f"sqlite:///{os.path.join(_TMP, 'test_hub.db')}"
os.environ["HUB_DATA_DIR"] = _TMP

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import models  # noqa: E402,F401  (registers tables)
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
