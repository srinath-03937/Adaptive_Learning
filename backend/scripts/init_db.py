"""Database initialization script: create tables (if needed) and seed demo catalog."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app.models  # noqa: F401
from app.core.logging import configure_logging
from app.database.base import Base
from app.database.seed import seed_demo_data
from app.database.session import SessionLocal, engine, init_pgvector_if_postgres


def main() -> None:
    configure_logging()
    init_pgvector_if_postgres()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
