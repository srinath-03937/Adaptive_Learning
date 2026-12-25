"""Reproducible orchestrator that trains all four ML components and logs real metrics."""

from pathlib import Path
from typing import Dict

from app.ml.completion_risk.trainer import train_completion_risk_model
from app.ml.knowledge_tracing.trainer import train_bkt
from app.ml.performance_prediction.trainer import train_performance_model
from app.ml.resource_recommendation.trainer import train_recommender_ranker


def run_all_training(artifacts_dir: str | Path) -> Dict[str, Dict]:
    return {
        "bkt": train_bkt(artifacts_dir),
        "performance": train_performance_model(artifacts_dir),
        "recommender": train_recommender_ranker(artifacts_dir),
        "completion_risk": train_completion_risk_model(artifacts_dir),
    }
