"""Dataset adapters for ASSISTments, EdNet, and synthetic demo BKT sequences."""

from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

# Normalized format: List of dicts with keys:
#   learner_id, skill_id, order_index, correct (0/1), difficulty (0..1)


def load_assistments_csv(path: str | Path) -> pd.DataFrame:
    """Adapt ASSISTments-style CSV (user_id, skill_id, order_id, correct)."""
    df = pd.read_csv(path)
    required = {"user_id", "correct"}
    if not required.issubset(df.columns):
        raise ValueError(f"ASSISTments CSV missing required columns: {required - set(df.columns)}")
    skill_col = "skill_id" if "skill_id" in df.columns else "problem_id"
    order_col = "order_id" if "order_id" in df.columns else None
    out = pd.DataFrame(
        {
            "learner_id": df["user_id"].astype(str),
            "skill_id": df[skill_col].astype(str),
            "order_index": df[order_col] if order_col else np.arange(len(df)),
            "correct": df["correct"].astype(int).clip(0, 1),
            "difficulty": 0.5,
        }
    )
    return out.sort_values(["learner_id", "skill_id", "order_index"]).reset_index(drop=True)


def load_ednet_csv(path: str | Path) -> pd.DataFrame:
    """Adapt EdNet KT1-style merged CSV (user_id, question_id, timestamp, user_answer, correct_answer)."""
    df = pd.read_csv(path)
    if "correct" in df.columns:
        correct = df["correct"].astype(int).clip(0, 1)
    elif {"user_answer", "correct_answer"}.issubset(df.columns):
        correct = (df["user_answer"] == df["correct_answer"]).astype(int)
    else:
        raise ValueError("EdNet CSV requires either 'correct' or ('user_answer', 'correct_answer').")
    order_col = "timestamp" if "timestamp" in df.columns else None
    skill_col = "skill_id" if "skill_id" in df.columns else "question_id"
    out = pd.DataFrame(
        {
            "learner_id": df["user_id"].astype(str),
            "skill_id": df[skill_col].astype(str),
            "order_index": df[order_col] if order_col else np.arange(len(df)),
            "correct": correct,
            "difficulty": 0.5,
        }
    )
    return out.sort_values(["learner_id", "skill_id", "order_index"]).reset_index(drop=True)


def generate_demo_bkt_sequences(
    n_learners: int = 180,
    n_skills: int = 5,
    steps_per_skill: int = 8,
    seed: int = 42,
) -> Tuple[pd.DataFrame, Dict[str, float]]:
    """Generate clearly labeled synthetic BKT development sequences (NOT real learner data)."""
    rng = np.random.default_rng(seed)
    true_params = {"p_init": 0.28, "p_learn": 0.22, "p_guess": 0.18, "p_slip": 0.09}
    rows: List[Dict] = []

    for l_idx in range(n_learners):
        for s_idx in range(n_skills):
            mastered = rng.random() < true_params["p_init"]
            for t in range(steps_per_skill):
                diff = float(np.clip(rng.normal(0.5, 0.15), 0.15, 0.85))
                p_corr = (1.0 - true_params["p_slip"]) if mastered else true_params["p_guess"]
                p_corr = float(np.clip(p_corr - (diff - 0.5) * 0.1, 0.05, 0.95))
                correct = int(rng.random() < p_corr)
                rows.append(
                    {
                        "learner_id": f"demo_learner_{l_idx}",
                        "skill_id": f"skill_{s_idx}",
                        "order_index": t,
                        "correct": correct,
                        "difficulty": round(diff, 3),
                    }
                )
                if not mastered and rng.random() < true_params["p_learn"]:
                    mastered = True

    return pd.DataFrame(rows), true_params
