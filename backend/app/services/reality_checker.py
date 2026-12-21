"""Deterministic Travel Reality Checker.

Audits an itinerary for time feasibility, operating hours, travel gaps,
excessive daily distance, and route backtracking.
"""

from __future__ import annotations

from app.schemas import (
    Issue,
    Itinerary,
    RealityReport,
    ReorderSuggestion,
    TravelPace,
)
from app.services.geo import (
    estimate_travel_minutes,
    hhmm_to_minutes,
    optimize_route_order,
    route_distance_km,
    route_travel_minutes,
)

DAY_OPEN_MINUTES = 8 * 60   # 08:00
DAY_CLOSE_MINUTES = 21 * 60  # 21:00

PACE_MAX_ACTIVITIES: dict[TravelPace, int] = {
    "relaxed": 4,
    "balanced": 6,
    "packed": 8,
}

MAX_DAILY_TRAVEL_KM = 45.0
MAX_DAILY_TRAVEL_MINUTES = 180
BACKTRACK_THRESHOLD_KM = 2.0
BACKTRACK_RATIO_THRESHOLD = 0.20


def check_itinerary(
    itinerary: Itinerary,
    pace: TravelPace = "balanced",
    repair_attempted: bool = False,
) -> RealityReport:
    """Evaluate how realistic an itinerary is and return a 0-100 score + issues."""
    issues: list[Issue] = []
    suggestions: list[str] = []
    reorder_suggestions: list[ReorderSuggestion] = []

    score = 100
    total_distance_km = 0.0
    total_travel_minutes = 0
    max_activities = PACE_MAX_ACTIVITIES[pace]

    for day in itinerary.days:
        acts = sorted(day.activities, key=lambda a: hhmm_to_minutes(a.start_time))

        if not acts:
            issues.append(
                Issue(
                    code="EMPTY_DAY",
                    severity="warning",
                    day_number=day.day_number,
                    message=f"Day {day.day_number} has no scheduled activities.",
                    suggestion="Add 2-4 activities or mark it as a free leisure day.",
                )
            )
            score -= 5
            continue

        # 1. Too many activities for chosen pace
        if len(acts) > max_activities:
            issues.append(
                Issue(
                    code="TOO_MANY_ACTIVITIES",
                    severity="warning",
                    day_number=day.day_number,
                    activity_ids=[a.id for a in acts],
                    message=(
                        f"Day {day.day_number} has {len(acts)} activities, which exceeds "
                        f"the {max_activities}-activity limit for '{pace}' pace."
                    ),
                    suggestion=f"Move or trim {len(acts) - max_activities} stop(s) to avoid burnout.",
                )
            )
            score -= 8

        # 2. Outside 08:00 - 21:00 active window
        for act in acts:
            start_min = hhmm_to_minutes(act.start_time)
            end_min = hhmm_to_minutes(act.end_time)
            if start_min < DAY_OPEN_MINUTES or end_min > DAY_CLOSE_MINUTES:
                issues.append(
                    Issue(
                        code="OUTSIDE_HOURS",
                        severity="warning",
                        day_number=day.day_number,
                        activity_ids=[act.id],
                        message=(
                            f"Day {day.day_number}: '{act.name}' ({act.start_time}-{act.end_time}) "
                            "is outside the recommended 08:00-21:00 window."
                        ),
                        suggestion="Shift this stop between 08:00 and 21:00.",
                    )
                )
                score -= 6

        # 3. Travel time & overlap checks between consecutive activities
        for prev, curr in zip(acts, acts[1:], strict=False):
            prev_end = hhmm_to_minutes(prev.end_time)
            curr_start = hhmm_to_minutes(curr.start_time)
            available_gap = curr_start - prev_end
            needed_travel = estimate_travel_minutes(
                prev.latitude, prev.longitude, curr.latitude, curr.longitude
            )

            if available_gap < needed_travel:
                issues.append(
                    Issue(
                        code="INSUFFICIENT_TRAVEL_TIME",
                        severity="error",
                        day_number=day.day_number,
                        activity_ids=[prev.id, curr.id],
                        message=(
                            f"Day {day.day_number}: only {available_gap} min between "
                            f"'{prev.name}' and '{curr.name}', but travel needs ~{needed_travel} min."
                        ),
                        suggestion=(
                            f"Push '{curr.name}' later by at least "
                            f"{needed_travel - available_gap} min or shorten '{prev.name}'."
                        ),
                    )
                )
                score -= 18

        # 4. Excessive daily travel distance/time
        day_dist = route_distance_km(acts)
        day_travel_min = route_travel_minutes(acts)
        total_distance_km += day_dist
        total_travel_minutes += day_travel_min

        if day_dist > MAX_DAILY_TRAVEL_KM or day_travel_min > MAX_DAILY_TRAVEL_MINUTES:
            issues.append(
                Issue(
                    code="EXCESSIVE_DAILY_TRAVEL",
                    severity="warning",
                    day_number=day.day_number,
                    activity_ids=[a.id for a in acts],
                    message=(
                        f"Day {day.day_number} requires ~{day_dist:.1f} km "
                        f"(~{day_travel_min} min) of local travel."
                    ),
                    suggestion="Cluster nearby attractions on the same day to cut transit fatigue.",
                )
            )
            score -= 10

        # 5. Route backtracking detection
        if len(acts) >= 3:
            optimized = optimize_route_order(acts)
            opt_dist = route_distance_km(optimized)
            saved_km = round(day_dist - opt_dist, 2)
            opt_min = route_travel_minutes(optimized)
            saved_min = max(0, day_travel_min - opt_min)

            if (
                day_dist > 0
                and saved_km >= BACKTRACK_THRESHOLD_KM
                and (saved_km / day_dist) >= BACKTRACK_RATIO_THRESHOLD
            ):
                issues.append(
                    Issue(
                        code="ROUTE_BACKTRACKING",
                        severity="warning",
                        day_number=day.day_number,
                        activity_ids=[a.id for a in acts],
                        message=(
                            f"Day {day.day_number} backtracks: reordering saves "
                            f"~{saved_km:.1f} km (~{saved_min} min)."
                        ),
                        suggestion="Apply the suggested route order to eliminate zigzagging.",
                    )
                )
                reorder_suggestions.append(
                    ReorderSuggestion(
                        day_number=day.day_number,
                        current_order_ids=[a.id for a in acts],
                        suggested_order_ids=[a.id for a in optimized],
                        distance_saved_km=saved_km,
                        time_saved_minutes=saved_min,
                    )
                )
                score -= 7

    score = max(0, min(100, score))
    has_errors = any(issue.severity == "error" for issue in issues)

    if score >= 80 and not has_errors:
        verdict = "realistic"
    elif score >= 55:
        verdict = "tight"
    else:
        verdict = "unrealistic"

    # Build deduplicated high-level suggestions
    seen: set[str] = set()
    for issue in issues:
        if issue.suggestion and issue.suggestion not in seen:
            suggestions.append(issue.suggestion)
            seen.add(issue.suggestion)
    if not suggestions:
        suggestions.append("Schedule looks well-paced with realistic travel buffers.")

    return RealityReport(
        score=score,
        verdict=verdict,
        total_distance_km=round(total_distance_km, 2),
        total_travel_minutes=total_travel_minutes,
        issues=issues,
        suggestions=suggestions,
        reorder_suggestions=reorder_suggestions,
        repair_attempted=repair_attempted,
    )
