# Local Setup & Environment Checklist

1. Copy `.env.example` to `.env`.
2. Set a strong `JWT_SECRET_KEY`.
3. Optional external credentials (backend only — never added to `frontend/`):
   - `YOUTUBE_API_KEY`: enables live YouTube Data API v3 search.
   - `GROQ_API_KEY`: enables Groq Whisper fallback transcription, Llama 3.3 structured notes, and synthesized RAG explanations.
4. For production PostgreSQL + pgvector + Redis + Celery, run `docker compose up --build`.
5. For local SQLite dev mode, set `DATABASE_URL=sqlite:///./alep_dev.db` and `CELERY_TASK_ALWAYS_EAGER=true`.
