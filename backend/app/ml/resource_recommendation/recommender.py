"""Hybrid Personalized Resource Recommendation Engine.

Combines:
  1. Content-based filtering (TF-IDF cosine similarity + profile/topic alignment).
  2. Collaborative filtering signals (other learners' completion/rating outcomes when available).
  3. Supervised ranking model (loaded XGBoost Ranker / Logistic baseline when trained).

Includes an explicit cold-start path using profile matching and content similarity.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DIFF_ORDER = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}


class HybridResourceRecommender:
    def __init__(self, artifacts_dir: str | Path) -> None:
        self.artifacts_dir = Path(artifacts_dir)
        self.ranker = None
        self.meta: Dict[str, Any] = {}
        self._load_ranker()

    def _load_ranker(self) -> None:
        model_path = self.artifacts_dir / "recommender_ranker.joblib"
        meta_path = self.artifacts_dir / "recommender_meta.json"
        if model_path.exists() and meta_path.exists():
            self.ranker = joblib.load(model_path)
            self.meta = json.loads(meta_path.read_text(encoding="utf-8"))

    def recommend(
        self,
        learner_profile: Dict[str, Any],
        resources: List[Dict[str, Any]],
        weak_topic_ids: set[str],
        interaction_stats: Dict[str, Dict[str, float]],
        collaborative_scores: Optional[Dict[str, float]] = None,
        top_k: int = 8,
    ) -> Dict[str, Any]:
        if not resources:
            return {"strategy": "empty", "model_version": "hybrid-v1", "items": []}

        has_history = bool(interaction_stats)
        collab = collaborative_scores or {}

        # Build content corpus for TF-IDF similarity
        query_parts = [
            learner_profile.get("course_title", ""),
            learner_profile.get("skill_level", ""),
            learner_profile.get("preferred_language", ""),
            learner_profile.get("learning_objective", ""),
            " ".join(learner_profile.get("weak_topic_titles", [])),
        ]
        query_text = " ".join(p for p in query_parts if p).strip() or "python biology"
        doc_texts = [
            f"{r.get('title', '')} {r.get('description', '')} {' '.join(r.get('tags', []))} {r.get('difficulty', '')} {r.get('language', '')}"
            for r in resources
        ]
        vectorizer = TfidfVectorizer(stop_words="english", max_features=500)
        try:
            matrix = vectorizer.fit_transform([query_text] + doc_texts)
            content_sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        except ValueError:
            content_sims = np.zeros(len(resources))

        learner_lang = (learner_profile.get("preferred_language") or "English").lower()
        learner_diff = DIFF_ORDER.get(learner_profile.get("skill_level", "Beginner"), 1)
        daily_mins = max(15, int(learner_profile.get("daily_study_minutes", 60)))

        scored_items: List[Dict[str, Any]] = []
        for idx, res in enumerate(resources):
            lang_match = 1.0 if (res.get("language", "").lower() == learner_lang) else 0.0
            res_diff = DIFF_ORDER.get(res.get("difficulty", "Beginner"), 1)
            diff_gap = abs(res_diff - learner_diff)
            diff_match = 1.0 if diff_gap == 0 else (0.5 if diff_gap == 1 else 0.1)
            is_weak_topic = 1.0 if (res.get("topic_id") in weak_topic_ids) else 0.0
            course_match = 1.0 if (res.get("course_id") == learner_profile.get("course_id")) else 0.0

            dur_mins = (res.get("duration_seconds") or 1800) / 60.0
            dur_fit = 1.0 if dur_mins <= daily_mins else max(0.2, daily_mins / dur_mins)

            i_stat = interaction_stats.get(res["id"], {})
            completed_flag = float(i_stat.get("completed", 0.0))
            rating_norm = float(i_stat.get("rating", 3.0)) / 5.0
            collab_score = float(collab.get(res["id"], 0.0))
            content_sim = float(content_sims[idx])

            if self.ranker is not None and has_history:
                feat = np.asarray(
                    [[content_sim, lang_match, diff_match, is_weak_topic, course_match, dur_fit, collab_score, rating_norm]],
                    dtype=float,
                )
                try:
                    raw_score = float(self.ranker.predict_proba(feat)[0][1])
                except AttributeError:
                    raw_score = float(self.ranker.predict(feat)[0])
                strategy = self.meta.get("algorithm", "hybrid_supervised_ranker")
                version = self.meta.get("version", "rec-v1")
            else:
                # Deterministic hybrid cold-start / content-weighted score
                raw_score = (
                    0.26 * course_match
                    + 0.22 * is_weak_topic
                    + 0.18 * lang_match
                    + 0.14 * diff_match
                    + 0.10 * dur_fit
                    + 0.10 * content_sim
                )
                if collab_score > 0:
                    raw_score = 0.85 * raw_score + 0.15 * collab_score
                strategy = "hybrid_content_collab" if collab_score > 0 else "cold_start_content_matching"
                version = "rec-coldstart-v1"

            # Mild penalty for already-completed items unless explicitly revising
            if completed_flag > 0:
                raw_score *= 0.82

            explanations: List[str] = []
            if is_weak_topic:
                explanations.append("Targets a topic where mastery is currently weak")
            if lang_match:
                explanations.append(f"Available in your preferred language ({res.get('language')})")
            if diff_gap == 0:
                explanations.append(f"Matches your current skill level ({res.get('difficulty')})")
            if dur_mins <= daily_mins:
                explanations.append("Fits comfortably inside your daily study time")
            if collab_score > 0.5:
                explanations.append("Helpful for learners with similar goals")
            if not explanations:
                explanations.append("Relevant to your selected learning track")

            scored_items.append(
                {
                    "resource": res,
                    "score": round(min(max(raw_score, 0.0), 1.0), 4),
                    "strategy": strategy,
                    "explanations": explanations,
                }
            )

        scored_items.sort(key=lambda item: item["score"], reverse=True)
        ranked = scored_items[:top_k]
        for rank_idx, item in enumerate(ranked, start=1):
            item["rank"] = rank_idx

        active_strategy = ranked[0]["strategy"] if ranked else "cold_start_content_matching"
        version = self.meta.get("version", "rec-coldstart-v1") if (self.ranker and has_history) else "rec-coldstart-v1"
        return {"strategy": active_strategy, "model_version": version, "items": ranked}
