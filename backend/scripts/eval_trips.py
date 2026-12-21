"""Evaluation script: generates 20 diverse sample trips and measures Reality Checker pass rate.

Run from backend/:
    .venv\\Scripts\\python.exe -m scripts.eval_trips
"""

from __future__ import annotations

import statistics
from datetime import date, timedelta

from app.ai.mock import MockLLMClient
from app.schemas import TripRequest
from app.services.planner import generate_trip_plan

DESTINATIONS = [
    ("Delhi", "Jaipur", 3, "mid", "balanced", ["heritage", "food"]),
    ("Mumbai", "Goa", 4, "budget", "relaxed", ["nature", "food"]),
    ("Bengaluru", "Mysuru", 2, "budget", "packed", ["culture", "sightseeing"]),
    ("Delhi", "Rishikesh", 3, "budget", "balanced", ["adventure", "nature"]),
    ("Delhi", "Udaipur", 3, "luxury", "relaxed", ["heritage", "relaxation"]),
    ("Kolkata", "Darjeeling", 4, "mid", "balanced", ["nature", "culture"]),
    ("Chennai", "Pondicherry", 3, "mid", "relaxed", ["food", "culture"]),
    ("Delhi", "Agra", 2, "budget", "packed", ["heritage", "shopping"]),
    ("Delhi", "Manali", 4, "mid", "balanced", ["adventure", "nature"]),
    ("Kochi", "Munnar", 3, "mid", "relaxed", ["nature", "relaxation"]),
    ("Delhi", "Varanasi", 3, "budget", "balanced", ["culture", "food"]),
    ("Delhi", "Shimla", 3, "mid", "relaxed", ["nature", "sightseeing"]),
    ("Delhi", "Leh", 5, "luxury", "balanced", ["adventure", "nature"]),
    ("Bengaluru", "Kochi", 3, "mid", "balanced", ["food", "culture"]),
    ("Mumbai", "Udaipur", 3, "luxury", "relaxed", ["heritage", "food"]),
    ("Hyderabad", "Goa", 3, "mid", "packed", ["nightlife", "nature"]),
    ("Jaipur", "Jodhpur", 2, "budget", "balanced", ["heritage", "shopping"]),
    ("Pune", "Mumbai", 2, "mid", "packed", ["food", "culture"]),
    ("Delhi", "Amritsar", 2, "budget", "balanced", ["food", "culture"]),
    ("Bengaluru", "Ooty", 3, "mid", "relaxed", ["nature", "sightseeing"]),
]


def run_evaluation() -> dict[str, object]:
    llm = MockLLMClient()
    start = date(2027, 2, 1)
    scores: list[int] = []
    realistic_count = 0
    zero_error_count = 0
    within_budget_count = 0

    for idx, (origin, dest, days, tier, pace, interests) in enumerate(DESTINATIONS):
        req = TripRequest(
            origin=origin,
            destination=dest,
            start_date=start + timedelta(days=idx),
            end_date=start + timedelta(days=idx + days - 1),
            travelers=2,
            budget_inr=60000 if tier == "luxury" else (35000 if tier == "mid" else 22000),
            budget_tier=tier,  # type: ignore[arg-type]
            pace=pace,  # type: ignore[arg-type]
            interests=interests,
        )
        plan = generate_trip_plan(req, llm)
        scores.append(plan.reality_report.score)
        if plan.reality_report.verdict == "realistic":
            realistic_count += 1
        if not any(i.severity == "error" for i in plan.reality_report.issues):
            zero_error_count += 1
        if plan.budget_report.within_budget:
            within_budget_count += 1

    total = len(DESTINATIONS)
    result = {
        "total_trips": total,
        "realistic_pass_count": realistic_count,
        "realistic_pass_rate_pct": round((realistic_count / total) * 100, 1),
        "zero_error_rate_pct": round((zero_error_count / total) * 100, 1),
        "within_budget_rate_pct": round((within_budget_count / total) * 100, 1),
        "avg_reality_score": round(statistics.mean(scores), 1),
        "min_score": min(scores),
        "max_score": max(scores),
    }
    return result


if __name__ == "__main__":
    summary = run_evaluation()
    print("=== TripMind AI Evaluation Summary (20 Sample Trips, Mock Mode) ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")
