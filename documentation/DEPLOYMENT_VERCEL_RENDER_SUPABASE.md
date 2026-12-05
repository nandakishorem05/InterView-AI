# Free Portfolio Deployment Guide (Vercel + Render + Supabase + Groq)

Use this guide when deploying **INTERVIEWMATE AI** as a live 24/7 public portfolio link using **$0 free tiers** (no credit card required).

> **Note:** Your local Windows 11 setup (`LLM_PROVIDER=ollama` + SQLite) remains the default and requires zero changes.

## 1. Create Free Supabase Database (PostgreSQL)
1. Sign in at [supabase.com](https://supabase.com) and create a new project (`interviewmate-ai`).
2. Go to **Project Settings -> Database -> Connection string -> URI** and select **Session pooler** (IPv4-compatible, port `5432` — required for Render free tier).
3. Copy the URI (`postgresql://postgres.xxx:PASSWORD@aws-0-...pooler.supabase.com:5432/postgres`).

## 2. Create Free Groq AI API Key
1. Sign in at [console.groq.com](https://console.groq.com) (free, no credit card).
2. Create an API key (`gsk_...`).

## 3. Deploy Backend to Render (Free Tier)
1. Push `INTERVIEWMATE_AI` to a GitHub repository.
2. Go to [render.com](https://render.com) -> **New +** -> **Web Service** (or **Blueprint** using `render.yaml`).
3. Configure:
   - **Root Directory:** `backend`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add Environment Variables on Render:
   - `LLM_PROVIDER` = `groq`
   - `LLM_API_BASE` = `https://api.groq.com/openai/v1`
   - `LLM_MODEL` = `llama-3.1-8b-instant`
   - `LLM_API_KEY` = `gsk_...`
   - `DATABASE_URL` = *(your Supabase Postgres URI)*
   - `CORS_ORIGINS` = `https://your-vercel-app.vercel.app` (update after Step 4)
5. Deploy and copy your Render URL (e.g., `https://interviewmate-ai-backend.onrender.com`). Verify `https://interviewmate-ai-backend.onrender.com/api/health` returns `{"status": "ok"}`.

## 4. Deploy Frontend to Vercel (Free Tier)
1. Go to [vercel.com](https://vercel.com) -> **Add New Project** -> import the GitHub repo.
2. Configure:
   - **Root Directory:** `frontend`
   - **Framework Preset:** `Vite`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Add Environment Variable on Vercel:
   - `VITE_API_BASE_URL` = `https://interviewmate-ai-backend.onrender.com/api`
4. Click **Deploy**, copy your `https://your-app.vercel.app` URL, and paste it into `CORS_ORIGINS` on Render!
