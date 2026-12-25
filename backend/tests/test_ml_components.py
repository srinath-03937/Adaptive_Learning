"""Unit and training tests for all four ML components."""

from pathlib import Path

from app.ml.completion_risk.model import CompletionRiskClassifier
from app.ml.completion_risk.trainer import train_completion_risk_model
from app.ml.knowledge_tracing.bkt import (
    BKTParams,
    classify_mastery_status,
    update_mastery,
    update_sequence,
)
from app.ml.knowledge_tracing.trainer import train_bkt
from app.ml.performance_prediction.model import PerformancePredictor
from app.ml.performance_prediction.trainer import train_performance_model
from app.ml.resource_recommendation.recommender import HybridResourceRecommender
from app.ml.resource_recommendation.trainer import train_recommender_ranker


def test_bkt_updates_monotonically():
    params = BKTParams(p_init=0.25, p_learn=0.20, p_guess=0.18, p_slip=0.10)
    higher = update_mastery(0.30, True, params, question_difficulty=0.5)
    lower = update_mastery(0.60, False, params, question_difficulty=0.5)
    assert higher > 0.30
    assert lower < 0.60

    final_m, probs = update_sequence([(True, 0.4), (True, 0.5), (True, 0.6)], params)
    assert final_m > 0.78
    assert len(probs) == 3
    status, priority = classify_mastery_status(final_m)
    assert status == "mastered"
    assert priority == 3


def test_bkt_training_and_metrics(tmp_path: Path):
    meta = train_bkt(tmp_path)
    assert meta["is_demo_trained"] is True
    assert "roc_auc" in meta["metrics"]
    assert "log_loss" in meta["metrics"]
    assert "accuracy" in meta["metrics"]
    assert Path(meta["artifact_path"]).exists()


def test_performance_prediction_training_and_inference(tmp_path: Path):
    # Before training, predictor must truthfully report unavailable
    untrained = PerformancePredictor(tmp_path)
    assert untrained.is_available is False
    assert untrained.predict({}) is None

    meta = train_performance_model(tmp_path)
    assert "mae" in meta["metrics"] and "rmse" in meta["metrics"] and "r2" in meta["metrics"]
    assert "mae" in meta["baseline_metrics"]

    predictor = PerformancePredictor(tmp_path)
    assert predictor.is_available is True
    out = predictor.predict(
        {
            "prev_avg_score": 72,
            "recent_score": 78,
            "topic_mastery": 0.75,
            "accuracy_rate": 0.76,
            "attempt_count": 5,
            "study_minutes_7d": 200,
            "revision_count": 3,
            "consistency_score": 0.8,
            "topic_difficulty_num": 1.0,
        }
    )
    assert out is not None
    assert 0 <= out["predicted_score"] <= 100
    assert out["is_demo_prediction"] is True
    assert len(out["feature_importance"]) > 0


def test_hybrid_recommender_cold_start_and_ranker(tmp_path: Path):
    resources = [
        {
            "id": "r1",
            "course_id": "c1",
            "topic_id": "t_weak",
            "title": "Python Loops Telugu Beginner",
            "description": "Learn for loops and while loops in Telugu",
            "language": "Telugu",
            "difficulty": "Beginner",
            "duration_seconds": 1200,
            "tags": ["loops", "telugu"],
        },
        {
            "id": "r2",
            "course_id": "c2",
            "topic_id": "t_other",
            "title": "Advanced Genetics English",
            "description": "DNA replication",
            "language": "English",
            "difficulty": "Advanced",
            "duration_seconds": 3600,
            "tags": ["dna"],
        },
    ]
    rec = HybridResourceRecommender(tmp_path)
    out = rec.recommend(
        learner_profile={
            "course_id": "c1",
            "course_title": "Python Programming",
            "skill_level": "Beginner",
            "preferred_language": "Telugu",
            "daily_study_minutes": 60,
            "learning_objective": "Skill development",
            "weak_topic_titles": ["Loops"],
        },
        resources=resources,
        weak_topic_ids={"t_weak"},
        interaction_stats={},
        top_k=2,
    )
    assert out["strategy"] == "cold_start_content_matching"
    assert out["items"][0]["resource"]["id"] == "r1"
    assert len(out["items"][0]["explanations"]) >= 2

    meta = train_recommender_ranker(tmp_path)
    assert "ndcg_at_k" in meta["metrics"]
    assert "precision_at_k" in meta["metrics"]


def test_completion_risk_training_and_inference(tmp_path: Path):
    meta = train_completion_risk_model(tmp_path)
    assert "roc_auc" in meta["metrics"]
    assert "f1" in meta["metrics"]

    clf = CompletionRiskClassifier(tmp_path)
    assert clf.is_available is True
    high_risk = clf.predict(
        {
            "missed_sessions": 6,
            "inactivity_days": 10,
            "completion_pct": 10,
            "recent_quiz_score": 32,
            "study_consistency": 0.1,
            "daily_available_minutes": 20,
            "remaining_topics": 10,
            "remaining_days": 5,
            "avg_minutes_per_topic": 90,
            "sessions_last_7d": 0,
        }
    )
    assert high_risk is not None
    assert high_risk["risk_level"] in {"medium", "high"}
    assert len(high_risk["corrective_actions"]) > 0
