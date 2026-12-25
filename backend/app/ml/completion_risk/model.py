"""Versioned inference wrapper for Completion Risk Classification."""

import json
from pathlib import Path
from typing import Dict, List, Optional

import joblib
import numpy as np

from app.ml.completion_risk.features import build_risk_feature_vector


class CompletionRiskClassifier:
    """Loads saved Random Forest / XGBoost completion risk artifact if available."""

    def __init__(self, artifacts_dir: str | Path) -> None:
        self.artifacts_dir = Path(artifacts_dir)
        self.model = None
        self.meta: Dict = {}
        self._load()

    def _load(self) -> None:
        model_path = self.artifacts_dir / "completion_risk_rf.joblib"
        meta_path = self.artifacts_dir / "completion_risk_meta.json"
        if model_path.exists() and meta_path.exists():
            self.model = joblib.load(model_path)
            self.meta = json.loads(meta_path.read_text(encoding="utf-8"))

    @property
    def is_available(self) -> bool:
        return self.model is not None

    def predict(self, features: Dict[str, float]) -> Optional[Dict]:
        if not self.is_available:
            return None

        vec = np.asarray([build_risk_feature_vector(features)], dtype=float)
        prob = float(self.model.predict_proba(vec)[0][1])
        if prob >= 0.65:
            level = "high"
        elif prob >= 0.35:
            level = "medium"
        else:
            level = "low"

        factors: List[str] = []
        actions: List[str] = []

        if features.get("missed_sessions", 0) >= 2:
            factors.append(f"{int(features['missed_sessions'])} overdue or missed study tasks")
            actions.append("Reschedule missed sessions across the next 3–5 days instead of overloading one day.")
        if features.get("inactivity_days", 0) >= 3:
            factors.append(f"{int(features['inactivity_days'])} days since last recorded study session")
            actions.append("Restart with a short 20-minute review task to rebuild momentum.")
        required_mins = features.get("remaining_topics", 0) * features.get("avg_minutes_per_topic", 60)
        avail_mins = max(1.0, features.get("remaining_days", 1)) * features.get("daily_available_minutes", 60)
        if required_mins > avail_mins:
            factors.append("Remaining workload exceeds available study time before target date")
            actions.append("Increase daily study availability or extend the target completion date.")
        if features.get("recent_quiz_score", 70) < 55:
            factors.append("Recent assessment scores indicate topic-level difficulty")
            actions.append("Switch to beginner-level explanations and complete targeted practice quizzes.")
        if not factors:
            factors.append("Current pace and consistency are aligned with your target schedule")
            actions.append("Maintain your current study rhythm and review flashcards regularly.")

        return {
            "risk_probability": round(prob, 4),
            "risk_level": level,
            "contributing_factors": factors,
            "corrective_actions": actions,
            "model_version": self.meta.get("version", "risk-rf-v1"),
            "is_demo_prediction": bool(self.meta.get("is_demo_trained", False)),
            "model_metrics": self.meta.get("metrics", {}),
        }
