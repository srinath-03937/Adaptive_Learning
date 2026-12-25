# Adaptive Learning and Intelligent Education Platform

**Subtitle:** A Personalized, ML-Powered Learning Ecosystem with Generative AI and Retrieval-Augmented Generation.

A modular, production-oriented Full Stack + Machine Learning + NLP + Generative AI + RAG application supporting **Python Programming** and **NEET Biology (NCERT Reference)** in **English** and **Telugu**.

---

## Key Capabilities

- **Authentication & User Isolation:** JWT access + refresh tokens, `bcrypt` password hashing, protected routes, strict per-user data isolation.
- **Intelligent Onboarding & Feasibility Checking:** Captures domain, skill level, language, daily availability, target completion date, and warns honestly if a deadline is infeasible while suggesting alternatives.
- **Prerequisite-Ordered Adaptive Roadmaps:** Topological scheduling, daily study plan, overdue task rescheduling, mastery-based workload adjustments, and preserved completion history.
- **YouTube Resource Discovery & Playback:** YouTube Data API v3 integration with quota caching, demo fallback catalog, embedded playback, and outcome interaction tracking.
- **Exact Two-Tier Video-to-Structured-Notes Pipeline:**
  1. Primary: `youtube-transcript-api` captions with timestamps.
  2. Fallback: `yt-dlp` (audio-only M4A) + 20 MB threshold FFmpeg chunking (30–40 min) + Groq `whisper-large-v3-turbo` with exponential backoff and guaranteed temp cleanup.
  3. Notes Generation: Chronological overlapping chunks (40 min / 6k–8k tokens) processed sequentially with Groq `llama-3.3-70b-versatile` producing all 15 structured sections, flashcards, and explicit uncertainty/AI disclosures.
- **4-Model Adaptive ML Engine:**
  1. **Bayesian Knowledge Tracing (BKT):** Topic mastery estimation & revision prioritization (AUC, Accuracy, Log Loss; ASSISTments/EdNet adapters).
  2. **Student Performance Prediction:** XGBoost Regressor vs. Random Forest baseline (MAE, RMSE, R²; leak-free features + feature importances).
  3. **Hybrid Resource Recommendation:** Content-based TF-IDF + collaborative outcomes + supervised ranking baseline with cold-start matching (Precision@K, Recall@K, NDCG@K).
  4. **Course Completion & Dropout Risk:** Random Forest Classifier vs. Logistic Regression baseline (Precision, Recall, F1, ROC-AUC, Brier calibration; supportive corrective actions).
- **Textbook-Grounded RAG (NEET Biology):** Authorized PDF/TXT/MD ingestion, Sentence Transformers embeddings, PostgreSQL `pgvector` cosine retrieval (SQLite cosine dev fallback), Groq Llama grounded Q&A with exact chapter/page citations and insufficient-evidence refusal.
- **Certifications, Revision & Analytics:** Verified/unverified certification transparency, interactive flip flashcards, bookmarked notes, and Recharts learning analytics computed from real DB records.

---

## Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── api/routes/         # FastAPI route handlers (thin layer)
│   │   ├── core/               # Config, security, logging, exceptions, deps
│   │   ├── database/           # Session, cross-dialect UUID/Vector types, demo seed
│   │   ├── models/             # 31 normalized SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response contracts
│   │   ├── services/           # Business logic & adaptive feedback loop
│   │   ├── ml/                 # BKT, Performance, Recommender, Completion Risk
│   │   ├── rag/                # Ingestion, embeddings, pgvector retriever, QA
│   │   ├── transcription/      # Two-tier caption + Whisper fallback pipeline
│   │   ├── notes_generation/   # Chunked Llama 3.3 structured notes generator
│   │   └── tasks/              # Celery + Redis background workers
│   ├── alembic/                # Database migrations
│   ├── scripts/                # init_db.py, train_demo_models.py
│   └── tests/                  # pytest unit & end-to-end integration tests
├── frontend/
│   └── src/
│       ├── app/                # Router & protected route setup
│       ├── components/ui/      # Reusable accessible UI primitives
│       ├── hooks/              # AuthContext
│       ├── layouts/            # Responsive AppLayout sidebar
│       ├── pages/              # All 20 required application pages
│       ├── services/           # Axios client with JWT refresh interceptor
│       └── types/              # Shared TypeScript interfaces
├── ml_data/                    # Raw, processed, and notebook folders (git-ignored data)
├── docs/                       # Architecture, ML, and setup documentation
├── docker-compose.yml          # PostgreSQL+pgvector, Redis, Backend, Celery, Frontend
└── .env.example
```

---

## Quick Start (Docker Compose)

```bash
cp .env.example .env
# Edit .env with your own JWT_SECRET_KEY and optional YOUTUBE_API_KEY / GROQ_API_KEY
docker compose up --build
```

Services:
- Frontend: `http://localhost:5173`
- Backend API & OpenAPI Docs: `http://localhost:8000/docs`
- PostgreSQL + pgvector: `localhost:5432`
- Redis: `localhost:6379`

---

## Local Development (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -r requirements.txt

# Optional: use local SQLite in .env -> DATABASE_URL=sqlite:///./alep_dev.db
alembic upgrade head
python scripts/init_db.py
python scripts/train_demo_models.py   # Trains clearly labeled demo ML artifacts
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Running Tests & Checks
```bash
# Backend
cd backend
pytest -v

# Frontend
cd frontend
npm run typecheck
npm test
npm run build
```

---

## Transparency & Academic Integrity Notes

- **Demo Mode (`DEMO_MODE=true`):** Seeds clearly labeled sample courses, resources, quizzes, and NCERT summary excerpts so every workflow works before external APIs are configured.
- **ML Honesty:** Un-trained models explicitly return `available: false` instead of fabricating predictions. Demo-trained artifacts produced by `scripts/train_demo_models.py` are clearly tagged `is_demo_trained: true` with genuine held-out test metrics.
- **RAG Guardrail:** When retrieved passages fail the similarity threshold, the engine refuses to answer rather than inventing textbook citations.
