# Learning Notes (Simple Hinglish)

Har phase ke baad yahan short notes add hote hain: kya banaya aur kaunse core software engineering concepts use hue.

---
## Step 0: Foundation (Schemas, Geo, Reality Checker, Budget, Mock AI)
- **Kya banaya:** FastAPI backend ka core engine — `schemas.py`, `geo.py`, `reality_checker.py`, `budget.py`, `MockLLMClient`, `planner.py`, aur 4 starter endpoints (`/api/health`, `/api/trips/generate`, `/api/trips/check`, `/api/trips/budget`).
- **Concepts seekhe:**
  - **Pydantic schemas:** Input/output data ko strictly validate karne ke liye (jaise `end_date >= start_date`, time format `HH:MM`).
  - **Deterministic logic vs AI:** Budget maths, haversine distance, aur route optimization normal Python code se kiya kyunki AI calculations me galti kar sakta hai.
  - **Interface / Abstract Base Class (`LLMClient`):** Isse Mock, Gemini aur Ollama ko bina business logic tode swap kar sakte hain.
  - **Mock mode:** Bina API key ya paisa kharch kiye poora app test karna.
