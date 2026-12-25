"""Training pipeline for Performance Prediction: XGBoost Regressor vs Random Forest baseline."""

import json
from pathlib import Path
from typing import Dict, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from xgboost import XGBRegressor

from app.ml.evaluation.metrics import regression_metrics
from app.ml.performance_prediction.features import FEATURE_NAMES


def _generate_demo_performance_data(n_samples: int = 800, seed: int = 42) -> pd.DataFrame:
    """Synthetic demonstration dataset strictly for development/testing when real logs are unavailable."""
    rng = np.random.default_rng(seed)
    mastery = rng.uniform(0.15, 0.95, n_samples)
    consistency = rng.uniform(0.1, 1.0, n_samples)
    prev_avg = np.clip(mastery * 78 + rng.normal(8, 9, n_samples), 15, 100)
    recent = np.clip(prev_avg + rng.normal(0, 7, n_samples), 10, 100)
    accuracy = np.clip(prev_avg / 100.0 + rng.normal(0, 0.05, n_samples), 0.1, 1.0)
    attempts = rng.integers(1, 15, n_samples)
    study_mins = rng.integers(15, 420, n_samples)
    revisions = rng.integers(0, 8, n_samples)
    diff = rng.choice([1.0, 2.0, 3.0], size=n_samples, p=[0.4, 0.4, 0.2])

    target = (
        0.35 * recent
        + 0.25 * prev_avg
        + 24.0 * mastery
        + 6.5 * consistency
        + 0.025 * study_mins
        + 1.3 * revisions
        - 4.2 * (diff - 1.0)
        + rng.normal(0, 5.5, n_samples)
    )
    target = np.clip(target, 5.0, 100.0)

    return pd.DataFrame(
        {
            "prev_avg_score": prev_avg,
            "recent_score": recent,
            "topic_mastery": mastery,
            "accuracy_rate": accuracy,
            "attempt_count": attempts,
            "study_minutes_7d": study_mins,
            "revision_count": revisions,
            "consistency_score": consistency,
            "topic_difficulty_num": diff,
            "target_score": target,
        }
    )


def train_performance_model(
    artifacts_dir: str | Path,
    dataset_path: Optional[str | Path] = None,
    version: str = "perf-xgb-v1",
) -> Dict:
    is_demo = dataset_path is None
    if is_demo:
        df = _generate_demo_performance_data()
        dataset_name = "synthetic_demo_performance (development only)"
    else:
        df = pd.read_csv(dataset_path)
        dataset_name = Path(dataset_path).name

    X = df[FEATURE_NAMES].to_numpy(dtype=float)
    y = df["target_score"].to_numpy(dtype=float)

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Baseline: Random Forest Regressor
    rf = RandomForestRegressor(n_estimators=120, max_depth=8, random_state=42)
    rf.fit(X_train, y_train)
    baseline_metrics = regression_metrics(y_test, rf.predict(X_test))

    # Primary: XGBoost Regressor
    xgb = XGBRegressor(
        n_estimators=160,
        max_depth=4,
        learning_rate=0.06,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        verbosity=0,
    )
    xgb.fit(X_train, y_train)
    xgb_metrics = regression_metrics(y_test, xgb.predict(X_test))

    out_dir = Path(artifacts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = out_dir / "performance_xgb.joblib"
    meta_path = out_dir / "performance_xgb_meta.json"
    joblib.dump(xgb, model_path)

    meta = {
        "model_name": "performance_prediction_xgb",
        "version": version,
        "algorithm": "XGBoost Regressor (baseline: Random Forest Regressor)",
        "dataset_name": dataset_name,
        "is_demo_trained": is_demo,
        "features": FEATURE_NAMES,
        "metrics": xgb_metrics,
        "baseline_metrics": baseline_metrics,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "artifact_path": str(model_path),
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta
