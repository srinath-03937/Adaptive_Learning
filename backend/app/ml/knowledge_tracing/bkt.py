"""Bayesian Knowledge Tracing (BKT) implementation for topic mastery estimation.

Parameters:
  - p_init  P(L0): Initial mastery probability before observing responses.
  - p_learn P(T) : Probability of transitioning from unmastered to mastered after an opportunity.
  - p_guess P(G) : Probability of answering correctly despite not mastering the skill.
  - p_slip  P(S) : Probability of answering incorrectly despite mastering the skill.
"""

from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class BKTParams:
    p_init: float = 0.25
    p_learn: float = 0.18
    p_guess: float = 0.20
    p_slip: float = 0.10

    def clamp(self) -> "BKTParams":
        return BKTParams(
            p_init=min(max(self.p_init, 0.01), 0.99),
            p_learn=min(max(self.p_learn, 0.01), 0.95),
            p_guess=min(max(self.p_guess, 0.01), 0.49),
            p_slip=min(max(self.p_slip, 0.01), 0.49),
        )


def predict_correct_prob(mastery: float, params: BKTParams) -> float:
    """Compute P(correct) given current latent mastery P(L_t)."""
    return mastery * (1.0 - params.p_slip) + (1.0 - mastery) * params.p_guess


def update_mastery(
    prior_mastery: float,
    is_correct: bool,
    params: BKTParams,
    question_difficulty: float = 0.5,
) -> float:
    """Posterior Bayes update + learning transition, lightly calibrated by item difficulty.

    Harder items (difficulty > 0.5) reduce effective guess probability slightly;
    easier items reduce effective slip slightly.
    """
    p = params.clamp()
    diff_offset = (float(question_difficulty) - 0.5) * 0.12
    eff_guess = min(max(p.p_guess - diff_offset, 0.02), 0.45)
    eff_slip = min(max(p.p_slip + diff_offset * 0.5, 0.02), 0.40)

    p_l = min(max(prior_mastery, 1e-4), 1.0 - 1e-4)

    if is_correct:
        numerator = p_l * (1.0 - eff_slip)
        denom = numerator + (1.0 - p_l) * eff_guess
    else:
        numerator = p_l * eff_slip
        denom = numerator + (1.0 - p_l) * (1.0 - eff_guess)

    posterior = numerator / max(denom, 1e-9)
    updated = posterior + (1.0 - posterior) * p.p_learn
    return round(min(max(updated, 0.01), 0.99), 4)


def update_sequence(
    responses: List[Tuple[bool, float]],
    params: BKTParams,
) -> Tuple[float, List[float]]:
    """Run BKT sequentially over (is_correct, difficulty) pairs."""
    mastery = params.p_init
    probs: List[float] = []
    for is_correct, difficulty in responses:
        probs.append(predict_correct_prob(mastery, params))
        mastery = update_mastery(mastery, is_correct, params, difficulty)
    return mastery, probs


def classify_mastery_status(mastery_prob: float) -> Tuple[str, int]:
    """Return (status_label, revision_priority) where 1 is highest urgency."""
    if mastery_prob >= 0.78:
        return "mastered", 3
    if mastery_prob >= 0.50:
        return "developing", 2
    return "weak", 1


def bkt_params_from_dict(data: Dict[str, float]) -> BKTParams:
    return BKTParams(
        p_init=float(data.get("p_init", 0.25)),
        p_learn=float(data.get("p_learn", 0.18)),
        p_guess=float(data.get("p_guess", 0.20)),
        p_slip=float(data.get("p_slip", 0.10)),
    ).clamp()
