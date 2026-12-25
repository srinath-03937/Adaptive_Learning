"""BKT training and evaluation pipeline using learner-level train/test split."""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from app.ml.evaluation.metrics import classification_metrics
from app.ml.knowledge_tracing.bkt import BKTParams, predict_correct_prob, update_mastery
from app.ml.knowledge_tracing.dataset_adapter import (
    generate_demo_bkt_sequences,
    load_assistments_csv,
    load_ednet_csv,
)


def _evaluate_bkt(df: pd.DataFrame, params: BKTParams) -> Tuple[List[int], List[float]]:
    y_true: List[int] = []
    y_prob: List[float] = []
    for (_lid, _sid), group in df.groupby(["learner_id", "skill_id"], sort=False):
        mastery = params.p_init
        for row in group.itertuples(index=False):
            y_prob.append(predict_correct_prob(mastery, params))
            y_true.append(int(row.correct))
            mastery = update_mastery(mastery, bool(row.correct), params, float(row.difficulty))
    return y_true, y_prob


def fit_bkt_grid(train_df: pd.DataFrame) -> BKTParams:
    """Grid-search BKT parameters minimizing log loss on training sequences."""
    best_loss = float("inf")
    best_params = BKTParams()
    for p_init in (0.15, 0.25, 0.35):
        for p_learn in (0.12, 0.20, 0.28):
            for p_guess in (0.15, 0.22):
                for p_slip in (0.08, 0.14):
                    candidate = BKTParams(p_init, p_learn, p_guess, p_slip)
                    yt, yp = _evaluate_bkt(train_df, candidate)
                    metrics = classification_metrics(yt, yp)
                    if metrics["log_loss"] < best_loss:
                        best_loss = metrics["log_loss"]
                        best_params = candidate
    return best_params


def train_bkt(
    artifacts_dir: str | Path,
    dataset_path: Optional[str | Path] = None,
    dataset_type: str = "auto",
    version: str = "bkt-v1",
) -> Dict:
    """Train and evaluate BKT against a global majority-rate baseline."""
    is_demo = dataset_path is None
    if is_demo:
        df, _ = generate_demo_bkt_sequences()
        dataset_name = "synthetic_demo_bkt (development only)"
    elif dataset_type == "ednet":
        df = load_ednet_csv(dataset_path)
        dataset_name = f"EdNet ({Path(dataset_path).name})"
    else:
        df = load_assistments_csv(dataset_path)
        dataset_name = f"ASSISTments ({Path(dataset_path).name})"

    # Learner-level split to avoid leakage
    learners = np.asarray(df["learner_id"].unique(), dtype=str).copy()
    rng = np.random.default_rng(42)
    rng.shuffle(learners)
    split_idx = int(len(learners) * 0.8)
    train_learners = set(learners[:split_idx])

    train_df = df[df["learner_id"].isin(train_learners)]
    test_df = df[~df["learner_id"].isin(train_learners)]

    fitted_params = fit_bkt_grid(train_df)
    yt, yp = _evaluate_bkt(test_df, fitted_params)
    metrics = classification_metrics(yt, yp)

    # Baseline: constant training correct rate
    baseline_prob = float(train_df["correct"].mean())
    baseline_metrics = classification_metrics(yt, [baseline_prob] * len(yt))

    out_dir = Path(artifacts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = out_dir / "bkt_model.json"

    payload = {
        "model_name": "knowledge_tracing_bkt",
        "version": version,
        "algorithm": "Bayesian Knowledge Tracing (Grid-fitted MLE)",
        "dataset_name": dataset_name,
        "is_demo_trained": is_demo,
        "params": {
            "p_init": fitted_params.p_init,
            "p_learn": fitted_params.p_learn,
            "p_guess": fitted_params.p_guess,
            "p_slip": fitted_params.p_slip,
        },
        "metrics": metrics,
        "baseline_metrics": baseline_metrics,
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
    }
    artifact_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    payload["artifact_path"] = str(artifact_path)
    return payload
