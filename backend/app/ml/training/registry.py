"""Central registry to inspect trained model metadata and register versions in DB."""

import json
from pathlib import Path
from typing import Dict, List

from sqlalchemy.orm import Session

from app.models.ml import ModelVersion

META_FILES = [
    "bkt_model.json",
    "performance_xgb_meta.json",
    "recommender_meta.json",
    "completion_risk_meta.json",
]


def load_all_model_metadata(artifacts_dir: str | Path) -> List[Dict]:
    base = Path(artifacts_dir)
    results: List[Dict] = []
    for fname in META_FILES:
        path = base / fname
        if path.exists():
            results.append(json.loads(path.read_text(encoding="utf-8")))
    return results


def sync_model_versions_to_db(db: Session, artifacts_dir: str | Path) -> List[ModelVersion]:
    synced: List[ModelVersion] = []
    for meta in load_all_model_metadata(artifacts_dir):
        existing = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.model_name == meta["model_name"],
                ModelVersion.version == meta["version"],
            )
            .first()
        )
        if existing:
            existing.metrics = meta.get("metrics", {})
            existing.baseline_metrics = meta.get("baseline_metrics", {})
            existing.is_demo_trained = bool(meta.get("is_demo_trained", False))
            existing.artifact_path = meta.get("artifact_path")
            synced.append(existing)
        else:
            mv = ModelVersion(
                model_name=meta["model_name"],
                version=meta["version"],
                algorithm=meta.get("algorithm", "unknown"),
                dataset_name=meta.get("dataset_name", "unknown"),
                is_demo_trained=bool(meta.get("is_demo_trained", False)),
                artifact_path=meta.get("artifact_path"),
                metrics=meta.get("metrics", {}),
                baseline_metrics=meta.get("baseline_metrics", {}),
                hyperparameters=meta.get("params", {}),
                is_active=True,
            )
            db.add(mv)
            synced.append(mv)
    db.commit()
    return synced
