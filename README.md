# Pan-India Zero-Wait Hospital OP & Doctor Availability AI Agent

Full-stack Hospital OP Concierge powered by **FastAPI**, **google-genai (`gemini-2.5-flash`)**, **Supabase (PostgreSQL)**, and **React (Vite + Tailwind CSS)**.

## Quick Start

### 1. Configure Environment
Copy `.env.example` to `.env` and fill in your `GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and optional `GOOGLE_PLACES_API_KEY` / `TELEGRAM_BOT_TOKEN`.

### 2. Initialize Supabase (Free Tier)
Run the following SQL files in the Supabase SQL Editor in order:
1. `supabase/schema.sql`
2. `supabase/seed.sql`

> Note: If Supabase or Gemini keys are not set yet, the backend automatically starts in `local_memory_fallback` / `offline-deterministic-fallback` mode with the exact Kurnool, Hyderabad, and Bengaluru seed data so you can verify all workflows locally.

### 3. Run Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 4. Run Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.
