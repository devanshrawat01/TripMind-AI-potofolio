# Architecture & Design Decisions

One-line log of autonomous decisions made during the build.

- **2026-12-21 | Step 0**: Starting from an empty workspace, created the full Step 0 foundation (`backend/app/schemas.py`, `geo.py`, `reality_checker.py`, `budget.py`, `MockLLM`, `planner.py`, core endpoints, tests) from scratch.
- **2026-12-21 | Step 0**: Using `py` launcher (Python 3.14.2) and `npm.cmd` because `python` resolves to the Windows Store alias and `npm.ps1` is blocked by PowerShell execution policy.
- **2026-12-21 | Step 0**: Using `bcrypt` directly (or `argon2-cffi` if wheels are available) instead of `passlib`, because `passlib` has compatibility issues with modern bcrypt and Python 3.13+.
- **2026-12-21 | Phase A**: Using SQLite (`sqlite:///./tripmind.db`) via SQLAlchemy 2.x + Alembic with JSON columns so switching to PostgreSQL only requires changing `DATABASE_URL`.
- **2026-12-21 | Phase A**: Using `PyJWT` (`jwt`) for HS256 JWT tokens to avoid unmaintained `python-jose` dependencies.
- **2026-12-21 | Phase C**: Gemini client calls the REST `generateContent` endpoint via `httpx` (zero extra heavy SDK dependency, easy timeout/429 retry/backoff, trivial to test with fakes).
- **2026-12-21 | Phase D**: External APIs (Open-Meteo, Nominatim, Overpass) use an in-memory TTL cache + Nominatim throttling (`>= 1.1s` between calls) + required `User-Agent` header to respect fair-use policies.
- **2026-12-21 | Phase E**: Avoiding hotlinked external photos; using curated CSS gradients and minimalist inline SVG illustrations for destination cards and empty states.
- **2026-12-21 | Phase E**: Using `jspdf` + `jspdf-autotable` for reliable client-side PDF itinerary export (free, works offline, crisp tables).
- **2026-12-21 | Phase E**: Using `recharts` for the Budget breakdown chart (lightweight, responsive, React-native).
- **2026-12-21 | Phase E**: Pinned `"overrides": { "rollup": "npm:@rollup/wasm-node@4.30.1" }` in `frontend/package.json` because Windows Smart App Control blocked the native `rollup-win32-x64-msvc.node` binary; WASM Rollup makes both Vitest and Vite production builds pass cleanly.
- **2026-12-21 | Phase F**: Kept `jspdf@2` and `react-router-dom@6` as documented audit items rather than running breaking `--force` upgrades mid-build; recorded exact findings in `docs/SECURITY.md`.
