"""Evaluation metrics for all four adaptive ML components."""

from typing import Dict, List, Sequence

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    f1_score,
    log_loss,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)


def classification_metrics(y_true: Sequence[int], y_prob: Sequence[float], threshold: float = 0.5) -> Dict[str, float]:
    yt = np.asarray(y_true, dtype=int)
    yp = np.clip(np.asarray(y_prob, dtype=float), 1e-6, 1.0 - 1e-6)
    pred = (yp >= threshold).astype(int)
    metrics: Dict[str, float] = {
        "accuracy": round(float(accuracy_score(yt, pred)), 4),
        "precision": round(float(precision_score(yt, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(yt, pred, zero_division=0)), 4),
        "f1": round(float(f1_score(yt, pred, zero_division=0)), 4),
        "log_loss": round(float(log_loss(yt, yp, labels=[0, 1])), 4),
        "brier_score": round(float(brier_score_loss(yt, yp)), 4),
    }
    if len(np.unique(yt)) > 1:
        metrics["roc_auc"] = round(float(roc_auc_score(yt, yp)), 4)
    else:
        metrics["roc_auc"] = 0.5
    return metrics


def regression_metrics(y_true: Sequence[float], y_pred: Sequence[float]) -> Dict[str, float]:
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    mae = mean_absolute_error(yt, yp)
    rmse = float(np.sqrt(mean_squared_error(yt, yp)))
    r2 = r2_score(yt, yp) if len(yt) > 1 else 0.0
    return {
        "mae": round(float(mae), 4),
        "rmse": round(rmse, 4),
        "r2": round(float(r2), 4),
    }


def ranking_metrics_at_k(relevances_list: List[List[int]], k: int = 5) -> Dict[str, float]:
    """Compute mean Precision@K, Recall@K, and NDCG@K across users/queries."""
    if not relevances_list:
        return {"precision_at_k": 0.0, "recall_at_k": 0.0, "ndcg_at_k": 0.0}

    precisions, recalls, ndcgs = [], [], []
    for rels in relevances_list:
        top_k = rels[:k]
        hits = sum(1 for r in top_k if r > 0)
        total_rel = sum(1 for r in rels if r > 0)
        precisions.append(hits / max(1, k))
        recalls.append(hits / max(1, total_rel) if total_rel > 0 else 0.0)

        dcg = sum((2**r - 1) / np.log2(i + 2) for i, r in enumerate(top_k))
        ideal = sorted(rels, reverse=True)[:k]
        idcg = sum((2**r - 1) / np.log2(i + 2) for i, r in enumerate(ideal))
        ndcgs.append(dcg / idcg if idcg > 0 else 0.0)

    return {
        "precision_at_k": round(float(np.mean(precisions)), 4),
        "recall_at_k": round(float(np.mean(recalls)), 4),
        "ndcg_at_k": round(float(np.mean(ndcgs)), 4),
    }
