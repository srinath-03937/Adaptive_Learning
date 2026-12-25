"""Feature definitions for Course Completion & Dropout Risk prediction."""

from typing import Dict, List

RISK_FEATURE_NAMES: List[str] = [
    "missed_sessions",
    "inactivity_days",
    "completion_pct",
    "recent_quiz_score",
    "study_consistency",
    "daily_available_minutes",
    "remaining_topics",
    "remaining_days",
    "avg_minutes_per_topic",
    "sessions_last_7d",
]


def build_risk_feature_vector(features: Dict[str, float]) -> List[float]:
    return [float(features.get(name, 0.0)) for name in RISK_FEATURE_NAMES]
