# Deployment Guide – ExamAI

## 1. Free / Low-Cost Architecture Options
- **Frontend:** Static React + Vite bundle (`npm run build` → `frontend/dist/`) deployable on **Vercel** or **Netlify** free tier.
- **Database:** **MongoDB Atlas** free tier (`M0`) or local **MongoDB Community Server**.
- **Backend:** FastAPI + Uvicorn (`python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`).

> [!IMPORTANT]
> **Free Hosting Limitation for Heavy AI Models:** Free-tier Python hosts (e.g., 512 MB RAM tiers) cannot reliably load `torch` + `flan-t5-small` + `all-MiniLM-L6-v2` in memory. For zero-cost full AI inference, run the FastAPI backend locally or on a VM with ≥ 2–4 GB RAM. When `torch`/`transformers` are absent or uncached, ExamAI automatically falls back to its lightweight local NLP template generator and TF-IDF cosine similarity (requires < 250 MB RAM).

## 2. Production Environment Variables
- `APP_ENV=production`
- `MONGO_URI=<your-mongodb-atlas-uri>`
- `MONGO_DB_NAME=examai_db`
- `JWT_SECRET_KEY=<strong-random-32+-char-secret>`
- `FRONTEND_URL=https://your-frontend-domain.vercel.app`
- `COOKIE_SECURE=true`
- `MODEL_CACHE_DIR=./model_cache`
