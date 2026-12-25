# Machine Learning Models & Datasets

| Component | Algorithm | Baseline | Metrics | Real Dataset Adapter |
|---|---|---|---|---|
| 1. Knowledge Tracing | Bayesian Knowledge Tracing (MLE grid fit) | Global training accuracy rate | AUC, Accuracy, Log Loss | ASSISTments, EdNet |
| 2. Performance Prediction | XGBoost Regressor | Random Forest Regressor | MAE, RMSE, R² | Platform quiz logs / custom CSV |
| 3. Resource Recommendation | Hybrid Content (TF-IDF) + Collab + Logistic Ranker Baseline (XGBRanker upgrade path) | Content similarity only | Precision@K, Recall@K, NDCG@K | Platform interaction logs |
| 4. Completion Risk | Random Forest Classifier | Scaled Logistic Regression | Precision, Recall, F1, ROC-AUC, Brier Score | OULAD (`Withdrawn`/`Fail` label disclosure) |

All training pipelines enforce leak-free features and learner-level or stratified splits. Raw datasets belong in `ml_data/raw/` (git-ignored). Development artifacts produced by `backend/scripts/train_demo_models.py` are strictly flagged `is_demo_trained: true`.
