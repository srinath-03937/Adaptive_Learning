"""Versioned inference wrapper for Student Performance Prediction (XGBoost Regressor)."""

import json
from pathlib import Path
from typing import Dict, List, Optional

import joblib
import numpy as np

from app.ml.performance_prediction.features import FEATURE_NAMES, build_feature_vector


class PerformancePredictor:
    """Loads a saved XGBoost regressor artifact if available; never fabricates predictions."""

    def __init__(self, artifacts_dir: str | Path) -> None:
        self.artifacts_dir = Path(artifacts_dir)
        self.model = None
        self.meta: Dict = {}
        self._load()

    def _load(self) -> None:
        model_path = self.artifacts_dir / "performance_xgb.joblib"
        meta_path = self.artifacts_dir / "performance_xgb_meta.json"
        if model_path.exists() and meta_path.exists():
            self.model = joblib.load(model_path)
            self.meta = json.loads(meta_path.read_text(encoding="utf-8"))

    @property
    def is_available(self) -> bool:
        return self.model is not None

    def predict(self, feature_dict: Dict[str, float]) -> Optional[Dict]:
        if not self.is_available:
            return None

        vec = np.asarray([build_feature_vector(feature_dict)], dtype=float)
        pred = float(np.clip(self.model.predict(vec)[0], 0.0, 100.0))
        rmse = float(self.meta.get("metrics", {}).get("rmse", 8.0))
        low = round(max(0.0, pred - rmse), 1)
        high = round(min(100.0, pred + rmse), 1)

        importances: Dict[str, float] = {}
        if hasattr(self.model, "feature_importances_"):
            raw_imp = self.model.feature_importances_
            total = float(np.sum(raw_imp)) or 1.0
            for name, val in sorted(
                zip(FEATURE_NAMES, raw_imp), key=lambda kv: kv[1], reverse=True
            ):
                importances[name] = round(float(val) / total, 4)

        areas: List[str] = []
        if feature_dict.get("topic_mastery", 0.5) < 0.55:
            areas.append("Strengthen foundational understanding of low-mastery topics before attempting harder quizzes.")
        if feature_dict.get("consistency_score", 0.5) < 0.5:
            areas.append("Increase weekly study consistency to stabilize recall.")
        if feature_dict.get("study_minutes_7d", 0) < 90:
            areas.append("Allocate more focused study time this week to build momentum.")
        if feature_dict.get("revision_count", 0) < 2:
            areas.append("Complete flashcard or note revision sessions prior to assessment.")

        return {
            "predicted_score": round(pred, 1),
            "confidence_low": low,
            "confidence_high": high,
            "feature_importance": importances,
            "improvement_areas": areas,
            "model_version": self.meta.get("version", "perf-xgb-v1"),
            "is_demo_prediction": bool(self.meta.get("is_demo_trained", False)),
            "model_metrics": self.meta.get("metrics", {}),
        }
