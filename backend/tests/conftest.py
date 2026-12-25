"""Pytest fixtures using an isolated temporary SQLite test database."""

import os
import tempfile
from pathlib import Path

import pytest

# Force test environment before importing app modules
_tmp_dir = tempfile.mkdtemp(prefix="alep_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp_dir) / 'test.db'}"
os.environ["DEMO_MODE"] = "true"
os.environ["CELERY_TASK_ALWAYS_EAGER"] = "true"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-characters-long"
os.environ["ML_ARTIFACTS_DIR"] = str(Path(_tmp_dir) / "artifacts")
os.environ["YOUTUBE_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

import app.models  # noqa: E402, F401
from app.database.base import Base  # noqa: E402
from app.database.seed import seed_demo_data  # noqa: E402
from app.database.session import SessionLocal, engine  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def artifacts_dir() -> Path:
    return Path(os.environ["ML_ARTIFACTS_DIR"])


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
