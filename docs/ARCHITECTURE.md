# TripMind AI — Architecture

## 1. System Architecture

Layered backend design (`routes → services → AI/data layers`) with zero business logic in route handlers.

```mermaid
flowchart LR
    U[Browser / PWA] --> FE["React + TypeScript + Vite\n(Leaflet, Recharts, jsPDF)"]
    FE -->|REST JSON + JWT| API["FastAPI Routes\n(health, auth, trips, discovery, public)"]
    API --> SVC["Deterministic Services\n(planner, reality_checker, budget, geo,\ncompanion, adaptation, checklist, compare)"]
    SVC --> DB[("SQLAlchemy 2.x\nSQLite / PostgreSQL")]
    SVC --> LLM["LLMClient Interface\n(Mock | Gemini | Ollama)"]
    SVC --> WX["Open-Meteo API\n(TTL Cached, No Key)"]
    SVC --> OSM["Nominatim + Overpass\n(Throttled + Cached)"]
```

## 2. Itinerary Generation & Repair Loop

```mermaid
flowchart TD
    A["TripRequest (Pydantic validated)"] --> B["Geocode & fetch OSM POIs + Weather\n(graceful fallback if unavailable)"]
    B --> C["LLMClient.generate_itinerary_json()"]
    C -->|HTTP 429 / error| FB["Retry with backoff → fallback to Mock\n(visible banner in UI)"]
    C --> D["Validate JSON with Pydantic\n(1 retry on invalid JSON)"]
    FB --> D
    D --> E["Travel Reality Checker\n(hours, travel gaps, distance, backtracking)"]
    E -->|Errors found & repair enabled| R["1x Repair Call to LLM with issues"]
    R --> E2["Re-check repaired itinerary\n(keep if score >= original)"]
    E -->|No errors| F["INR Budget Estimator + Optimizer"]
    E2 --> F
    F --> G["Save Trip + Version 1 in DB"]
```

## 3. Database ER Diagram

```mermaid
erDiagram
    USERS ||--o{ TRIPS : owns
    TRIPS ||--o{ TRIP_VERSIONS : tracks

    USERS {
        int id PK
        string email UK
        string full_name
        string hashed_password
        datetime created_at
    }

    TRIPS {
        int id PK
        int user_id FK
        string title
        string destination
        string start_date
        string end_date
        int travelers
        float budget_inr
        json request_json
        json itinerary_json
        json reality_report_json
        json budget_report_json
        string provider_used
        string fallback_message
        string share_token UK
        datetime created_at
        datetime updated_at
    }

    TRIP_VERSIONS {
        int id PK
        int trip_id FK
        int version_number
        string change_note
        json itinerary_json
        json reality_report_json
        json budget_report_json
        datetime created_at
    }
```
