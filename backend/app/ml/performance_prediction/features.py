"""Leak-free feature extraction for Student Performance Prediction."""

from typing import Dict, List

FEATURE_NAMES: List[str] = [
    "prev_avg_score",
    "recent_score",
    "topic_mastery",
    "accuracy_rate",
    "attempt_count",
    "study_minutes_7d",
    "revision_count",
    "consistency_score",
    "topic_difficulty_num",
]

DIFFICULTY_MAP = {"Beginner": 1.0, "Intermediate": 2.0, "Advanced": 3.0}


def build_feature_vector(features: Dict[str, float]) -> List[float]:
    return [float(features.get(name, 0.0)) for name in FEATURE_NAMES]


def difficulty_to_numeric(difficulty: str) -> float:
    return DIFFICULTY_MAP.get(difficulty, 1.5)
