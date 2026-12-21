# YOUR_TODO — Tumhe Kya Karna Hai (Simple Hinglish Checklist)

Yeh file sabse important hai! Yahan numbered checklist hai un cheezon ki jo sirf tum kar sakte ho (software install, accounts, API keys, etc.).
Har item complete hone par `[ ]` ko `[x]` kar dena.

---

## Status Summary (Automated Checks)
- [x] **Python 3.14.2** already installed hai (`py` command se kaam karta hai).
- [x] **Node.js v26.15.1** and **npm 11.21.3** already installed hain (`npm.cmd` use karna padta hai).
- [x] **Git 2.55.0** already installed hai aur user name/email set hai.
- [ ] Docker installed nahi hai (optional hai — local run ke liye zaroorat nahi).

---

## 1. (Optional) PowerShell me `npm` aur `python` direct chalane ka fix
Abhi PowerShell me `npm` run karne par execution policy error aata hai (isliye maine `npm.cmd` use kiya).

- **Kya karna hai:** PowerShell me CurrentUser ke liye script execution allow karo (sirf ek baar).
- **Exact command:**
  ```powershell
  Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
  ```
- **Kaise check karein:** Naya PowerShell kholo aur run karo `npm --version`. Version number (jaise `11.21.3`) dikhna chahiye.
- **Fail ho toh kya bhejna hai:** Pura red error message copy karke bhejo.

---

## 2. (Optional, Real AI ke liye) Free Google Gemini API Key lagao
App bina kisi key ke **mock mode** me puri tarah chalti hai! Jab real AI itineraries chahiye hon, tab yeh karo.

- **Kya karna hai:** Google AI Studio se free Gemini API key banao aur `.env` me paste karo.
- **Exact steps:**
  1. Browser me kholo: https://aistudio.google.com/
  2. Google account se login karo.
  3. **Get API key** -> **Create API key** click karo aur key copy karo.
  4. Project root folder me `.env.example` ko copy karke `.env` naam se save karo:
     ```powershell
     Copy-Item .env.example .env
     ```
  5. `.env` kholo aur yeh 2 lines update karo:
     ```env
     LLM_PROVIDER=gemini
     LLM_API_KEY=yahan_apni_real_key_paste_karo
     ```
  6. Backend restart karo.
- **Kaise check karein:** Backend start karke `http://localhost:8000/api/health` kholo — `llm_provider` me `"gemini"` dikhna chahiye. Naya trip generate karne par activities par `[MOCK]` nahi hoga.
- **Fail ho toh kya bhejna hai:** UI me jo warning banner dikhta hai uska text aur backend terminal ka last 15 lines error bhejo (API key kabhi mat bhejna!).

---

## 3. (Optional, Local Free AI) Ollama Install karna (Bina internet/quota ke AI)
Agar Gemini ka quota khatam ho ya offline real AI chahiye toh Ollama try kar sakte ho.

- **Exact steps:**
  1. https://ollama.com/download se Windows installer download karke install karo.
  2. Terminal me model pull karo:
     ```powershell
     ollama pull llama3.2
     ```
  3. `.env` me set karo:
     ```env
     LLM_PROVIDER=ollama
     OLLAMA_BASE_URL=http://localhost:11434
     OLLAMA_MODEL=llama3.2
     ```
- **Kaise check karein:** `ollama list` me `llama3.2` dikhna chahiye.

---

## 4. (Optional) Docker Desktop Install karna
Sirf tab zaroorat hai jab `docker-compose.yml` test karna ho. Normal development bina Docker ke chalti hai.

- **Exact steps:**
  1. https://www.docker.com/products/docker-desktop/ se Docker Desktop install karo.
  2. System restart karo aur Docker Desktop start karo.
  3. Project root me run karo:
     ```powershell
     docker compose up --build
     ```
- **Kaise check karein:** `docker --version` aur `http://localhost:5173` khulna chahiye.

---

## 5. (Portfolio / Resume ke liye) GitHub Repo banana & Free Deploy karna
Maine security ke liye kahin `git push` nahi kiya hai. Jab tum ready ho:

- **Exact steps:**
  1. GitHub pe naya **public** repo banao (naam: `tripmind-ai`).
  2. Exact commands:
     ```powershell
     git remote add origin https://github.com/<tumhara-username>/tripmind-ai.git
     git push -u origin main
     ```
  3. Free deployment ke exact steps `docs/DEPLOYMENT.md` me likhe hain (Render + Vercel).
  4. Real app run karke 3-4 screenshots lo aur `README.md` ke screenshot placeholders replace karo.
- **Kaise check karein:** GitHub pe saare folders aur green Actions CI badge dikhna chahiye.
- **Fail ho toh kya bhejna hai:** Terminal ka git error ya GitHub Actions failing job ka log bhejo.

---

## 6. Production Secret Key change karna (Deploy karte waqt)
Deploy karne se pehle `.env` / Render env var me strong `JWT_SECRET_KEY` dalna zaroori hai.

- **Exact command (random key generate karne ke liye):**
  ```powershell
  py -c "import secrets; print(secrets.token_urlsafe(48))"
  ```
- **Kaise check karein:** Output ek lamba random string hoga; usko Render dashboard me `JWT_SECRET_KEY` me paste karo.

---

## 7. Quick Start (Instant Demo Try Karo!)
Backend database already seeded hai **demo account** ke saath (`demo@tripmind.ai` / `DemoPass123!`):
- **Terminal 1 (Backend):**
  ```powershell
  backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
  ```
- **Terminal 2 (Frontend):**
  ```powershell
  npm.cmd --prefix frontend run dev
  ```
- Browser me kholo: **http://localhost:5173** aur login karo (ya naya account register karo).

> **Note:** Windows Smart App Control ne native `rollup-win32-x64-msvc.node` ko block kiya tha, isliye maine `frontend/package.json` me `@rollup/wasm-node` override add kiya hai — ab `npm.cmd test` aur `npm.cmd run build` dono smoothly chalte hain!
