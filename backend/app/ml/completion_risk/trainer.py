"""Training pipeline for Course Completion Risk (Random Forest vs Logistic baseline).

Note on labels:
  Public datasets such as OULAD provide course withdrawal/fail labels rather than personalized
  deadline-miss labels. When running on real OULAD CSVs, map `final_result in {'Withdrawn', 'Fail'}`
  to `target_risk=1` and explicitly disclose this label definition.
"""

import json
from pathlib import Path
from typing import Dict, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.completion_risk.features import RISK_FEATURE_NAMES
from app.ml.evaluation.metrics import classification_metrics


def _generate_demo_risk_data(n_samples: int = 900, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    missed = rng.integers(0, 8, n_samples)
    inactivity = rng.integers(0, 14, n_samples)
    completion = rng.uniform(0.0, 100.0, n_samples)
    recent_score = rng.uniform(20.0, 100.0, n_samples)
    consistency = rng.uniform(0.05, 1.0, n_samples)
    daily_mins = rng.integers(15, 180, n_samples)
    rem_topics = rng.integers(1, 15, n_samples)
    rem_days = rng.integers(2, 60, n_samples)
    avg_mins = rng.uniform(35.0, 110.0, n_samples)
    sessions_7d = rng.integers(0, 10, n_samples)

    time_ratio = (rem_topics * avg_mins) / np.maximum(rem_days * daily_mins, 1.0)
    logit = (
        0.52 * missed
        + 0.25 * inactivity
        + 1.65 * (time_ratio - 1.0)
        - 0.032 * completion
        - 0.025 * (recent_score - 50.0)
        - 1.8 * consistency
        - 0.22 * sessions_7d
        + rng.normal(0, 0.55, n_samples)
    )
    prob = 1.0 / (1.0 + np.exp(-logit))
    target = (rng.random(n_samples) < prob).astype(int)

    return pd.DataFrame(
        {
            "missed_sessions": missed,
            "inactivity_days": inactivity,
            "completion_pct": completion,
            "recent_quiz_score": recent_score,
            "study_consistency": consistency,
            "daily_available_minutes": daily_mins,
            "remaining_topics": rem_topics,
            "remaining_days": rem_days,
            "avg_minutes_per_topic": avg_mins,
            "sessions_last_7d": sessions_7d,
            "target_risk": target,
        }
    )


def train_completion_risk_model(
    artifacts_dir: str | Path,
    dataset_path: Optional[str | Path] = None,
    version: str = "risk-rf-v1",
) -> Dict:
    is_demo = dataset_path is None
    if is_demo:
        df = _generate_demo_risk_data()
        dataset_name = "synthetic_demo_completion_risk (development only)"
    else:
        df = pd.read_csv(dataset_path)
        dataset_name = Path(dataset_path).name

    X = df[RISK_FEATURE_NAMES].to_numpy(dtype=float)
    y = df["target_risk"].to_numpy(dtype=int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Baseline: Scaled Logistic Regression
    baseline = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500, random_state=42))
    baseline.fit(X_train, y_train)
    baseline_metrics = classification_metrics(y_test, baseline.predict_proba(X_test)[:, 1])

    # Primary: Random Forest Classifier
    rf = RandomForestClassifier(
        n_estimators=180,
        max_depth=8,
        min_samples_leaf=4,
        class_weight="balanced",
        random_state=42,
    )
    rf.fit(X_train, y_train)
    metrics = classification_metrics(y_test, rf.predict_proba(X_test)[:, 1])

    out_dir = Path(artifacts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = out_dir / "completion_risk_rf.joblib"
    meta_path = out_dir / "completion_risk_meta.json"
    joblib.dump(rf, model_path)

    meta = {
        "model_name": "completion_risk_classifier",
        "version": version,
        "algorithm": "Random Forest Classifier (baseline: Logistic Regression)",
        "dataset_name": dataset_name,
        "is_demo_trained": is_demo,
        "features": RISK_FEATURE_NAMES,
        "label_definition": "target_risk=1 indicates missed deadline / dropout risk event",
        "metrics": metrics,
        "baseline_metrics": baseline_metrics,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "artifact_path": str(model_path),
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta
