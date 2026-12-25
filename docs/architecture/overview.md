# System Architecture Overview

```mermaid
flowchart LR
  UI["React 18 + Vite + Tailwind"] -->|REST + JWT| API["FastAPI Backend"]
  API --> SVC["Domain Services"]
  SVC --> DB["PostgreSQL + pgvector"]
  SVC --> REDIS["Redis Cache & Broker"]
  REDIS --> CELERY["Celery Workers"]
  CELERY --> TR["Two-Tier Transcription\n(Captions -> yt-dlp + FFmpeg + Whisper)"]
  TR --> LLM["Chunked Notes Generator\n(Groq Llama 3.3 70B)"]
  SVC --> ML["Adaptive ML Engine\n(BKT, XGBoost, Hybrid Rec, Risk)"]
  SVC --> RAG["RAG Engine\n(Sentence Transformers + pgvector)"]
```

## Adaptive Feedback Loop

1. Learner completes onboarding -> feasibility checked -> prerequisite-ordered roadmap generated.
2. Learner discovers YouTube videos, watches, and records completion/feedback interactions.
3. Learner processes a lecture into structured timestamped notes and flashcards.
4. Learner attempts a topic quiz.
5. **BKT** updates topic mastery probability (`mastered` / `developing` / `weak`).
6. **XGBoost Regressor** updates predicted future assessment score with feature importance.
7. **Hybrid Recommender** refreshes personalized resource rankings with plain-English explanations.
8. **Completion-Risk Classifier** evaluates deadline miss risk and suggests supportive actions.
9. **Adaptive Scheduler** reschedules overdue tasks, expands practice for weak topics, condenses mastered reviews, and strictly preserves completed progress.
