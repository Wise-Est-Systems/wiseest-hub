"""Database engine and session wiring. SQLite, single file, no server."""
from __future__ import annotations

import os
from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


def _load_env_file() -> None:
    """Load backend/.env.local (gitignored) into the environment if present.
    Holds secrets like HUB_GITHUB_TOKEN so they never live in the repo or plists."""
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env.local")
    if not os.path.exists(path):
        return
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


_load_env_file()

# DB lives next to the backend so it persists with the repo / volume.
DATA_DIR = os.environ.get(
    "HUB_DATA_DIR", os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
)
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "hub.db")
DB_URL = os.environ.get("HUB_DB_URL", f"sqlite:///{DB_PATH}")

engine = create_engine(
    DB_URL,
    connect_args={"check_same_thread": False} if DB_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def now_utc() -> datetime:
    """Single source of 'now'. Timezone-aware UTC."""
    return datetime.now(timezone.utc)


def init_db() -> None:
    """Create tables if they do not exist."""
    from app import models  # noqa: F401  (registers mappers)

    Base.metadata.create_all(bind=engine)


def get_session():
    """FastAPI dependency: yields a session, always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
