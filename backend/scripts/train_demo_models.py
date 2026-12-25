"""CLI script to train development/demo ML model artifacts and register them in the DB."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app.models  # noqa: F401
from app.core.config import get_settings
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.ml.training.registry import sync_model_versions_to_db
from app.ml.training.run_all import run_all_training


def main() -> None:
    settings = get_settings()
    artifacts_dir = Path(settings.ML_ARTIFACTS_DIR)
    print(f"Training all 4 ML components using development/demo data -> {artifacts_dir}")
    results = run_all_training(artifacts_dir)
    for key, meta in results.items():
        print(f"\n[{key}] {meta['algorithm']}")
        print(f"  Dataset : {meta['dataset_name']}")
        print(f"  Metrics : {json.dumps(meta['metrics'])}")
        print(f"  Baseline: {json.dumps(meta['baseline_metrics'])}")

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        synced = sync_model_versions_to_db(db, artifacts_dir)
        print(f"\nRegistered {len(synced)} model version(s) in database.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
