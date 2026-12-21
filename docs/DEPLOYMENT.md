# Free Deployment Guide (Zero Cost)

No deployments were run automatically. Follow these steps when you want TripMind AI live on the internet at zero cost.

## Option A (Recommended): Render (Backend) + Vercel (Frontend)

### 1. Deploy Backend on Render (Free Web Service)
1. Push this repo to GitHub (see `docs/YOUR_TODO.md`).
2. Create a free account at https://render.com → **New → Web Service**.
3. Connect your GitHub repo and configure:
   - **Root Directory:** `backend`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add environment variables in Render Dashboard:
   - `APP_ENV=production`
   - `JWT_SECRET_KEY=<generate using: py -c "import secrets; print(secrets.token_urlsafe(48))">`
   - `DATABASE_URL=<optional free Neon/Supabase Postgres URL; leave empty for ephemeral SQLite>`
   - `CORS_ORIGINS=https://your-app.vercel.app`
   - `LLM_PROVIDER=mock` (or `gemini` + `LLM_API_KEY=<your key>`)
   - `DEMO_MODE=true` (seeds recruiter demo account on boot)
5. Wait for deploy and copy your Render URL (e.g., `https://tripmind-api.onrender.com`).

> **Note:** On Render free tier, SQLite files reset on redeploy/sleep. For persistent trips, attach a free **Neon** (https://neon.tech) or **Supabase** PostgreSQL database and paste its URL into `DATABASE_URL`.

### 2. Deploy Frontend on Vercel (Free Hobby Plan)
1. Sign in to https://vercel.com with GitHub → **Add New Project**.
2. Select your repo and configure:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Vite
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Add environment variable:
   - `VITE_API_URL=https://tripmind-api.onrender.com`
4. Deploy and copy your Vercel URL.
5. Update Render's `CORS_ORIGINS` to match your exact Vercel URL and redeploy backend.

## Option B: Netlify (Frontend) + Fly.io (Backend)
- **Netlify:** Set base directory `frontend`, publish directory `dist`, build `npm run build`, env `VITE_API_URL`.
- **Fly.io:** Run `fly launch` inside `backend/` using the provided `Dockerfile`.

## Post-Deploy Smoke-Test Checklist
- [ ] `GET https://<backend>/api/health` returns `{"status": "ok", "database": "connected"}`.
- [ ] Register a new user on the frontend and refresh page (JWT stays valid).
- [ ] Create a 3-day trip, verify Leaflet map pins render and Budget says `estimate`.
- [ ] Send an AI Travel Companion instruction (`Add a cafe on day 1`) and confirm diff appears.
- [ ] Click **Export PDF** and confirm PDF downloads cleanly.
- [ ] Open a generated `/shared/<token>` link in an incognito tab (no login required).
