"""Training pipeline for the supervised Resource Recommendation ranker baseline."""

import json
from pathlib import Path
from typing import Dict, List

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

from app.ml.evaluation.metrics import ranking_metrics_at_k


def train_recommender_ranker(
    artifacts_dir: str | Path,
    version: str = "rec-logreg-v1",
) -> Dict:
    """Train a transparent supervised ranking baseline on synthetic interaction data (dev only)."""
    rng = np.random.default_rng(42)
    n_queries = 150
    items_per_query = 10

    X_rows, y_rows, groups = [], [], []
    for q_idx in range(n_queries):
        for _ in range(items_per_query):
            content_sim = rng.uniform(0.0, 1.0)
            lang_match = float(rng.random() < 0.65)
            diff_match = float(rng.choice([0.1, 0.5, 1.0]))
            is_weak = float(rng.random() < 0.35)
            course_match = float(rng.random() < 0.7)
            dur_fit = rng.uniform(0.3, 1.0)
            collab = rng.uniform(0.0, 1.0)
            rating_norm = rng.uniform(0.4, 1.0)

            logit = (
                2.0 * content_sim
                + 1.3 * lang_match
                + 1.1 * diff_match
                + 1.4 * is_weak
                + 1.2 * course_match
                + 0.7 * dur_fit
                + 0.9 * collab
                + 0.6 * rating_norm
                - 4.8
            )
            prob = 1.0 / (1.0 + np.exp(-logit))
            label = int(rng.random() < prob)
            X_rows.append([content_sim, lang_match, diff_match, is_weak, course_match, dur_fit, collab, rating_norm])
            y_rows.append(label)
            groups.append(q_idx)

    X = np.asarray(X_rows, dtype=float)
    y = np.asarray(y_rows, dtype=int)
    groups_arr = np.asarray(groups)

    unique_q = np.unique(groups_arr)
    train_q, test_q = train_test_split(unique_q, test_size=0.2, random_state=42)
    train_mask = np.isin(groups_arr, train_q)

    # Supervised ranking baseline (XGBRanker can replace this once sufficient real interactions exist)
    model = LogisticRegression(max_iter=500, random_state=42)
    model.fit(X[train_mask], y[train_mask])

    # Evaluate Precision@5, Recall@5, NDCG@5 per test query
    relevances_list: List[List[int]] = []
    baseline_relevances: List[List[int]] = []
    for q in test_q:
        mask = groups_arr == q
        probs = model.predict_proba(X[mask])[:, 1]
        order = np.argsort(-probs)
        relevances_list.append(y[mask][order].tolist())
        # Baseline: content similarity only (column 0)
        base_order = np.argsort(-X[mask][:, 0])
        baseline_relevances.append(y[mask][base_order].tolist())

    metrics = ranking_metrics_at_k(relevances_list, k=5)
    baseline_metrics = ranking_metrics_at_k(baseline_relevances, k=5)

    out_dir = Path(artifacts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = out_dir / "recommender_ranker.joblib"
    meta_path = out_dir / "recommender_meta.json"
    joblib.dump(model, model_path)

    meta = {
        "model_name": "resource_recommendation_ranker",
        "version": version,
        "algorithm": "Hybrid Logistic Ranker Baseline (documenting XGBRanker upgrade path)",
        "dataset_name": "synthetic_demo_interactions (development only)",
        "is_demo_trained": True,
        "metrics": metrics,
        "baseline_metrics": baseline_metrics,
        "artifact_path": str(model_path),
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta
