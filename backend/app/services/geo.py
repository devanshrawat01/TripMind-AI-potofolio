"""Deterministic geospatial helpers: distance, travel time, and route ordering."""

from __future__ import annotations

import math

from app.schemas import Activity

# Average urban travel speed (km/h) including traffic & waiting time.
DEFAULT_CITY_SPEED_KMH = 22.0
EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in kilometers between two GPS points."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_KM * c


def estimate_travel_minutes(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
    speed_kmh: float = DEFAULT_CITY_SPEED_KMH,
) -> int:
    """Estimate road travel time in minutes between two points.

    Uses a 1.3x road detour factor over straight-line haversine distance
    plus a small 5-minute buffer for parking/walking to the gate.
    """
    straight_km = haversine_km(lat1, lon1, lat2, lon2)
    if straight_km < 0.15:
        return 5
    road_km = straight_km * 1.3
    minutes = (road_km / max(speed_kmh, 5.0)) * 60.0 + 5.0
    return max(5, int(math.ceil(minutes)))


def route_distance_km(activities: list[Activity]) -> float:
    """Total sequential distance in km across a list of activities."""
    if len(activities) < 2:
        return 0.0
    total = 0.0
    for prev, curr in zip(activities, activities[1:], strict=False):
        total += haversine_km(prev.latitude, prev.longitude, curr.latitude, curr.longitude)
    return round(total, 2)


def route_travel_minutes(activities: list[Activity]) -> int:
    """Total estimated sequential travel minutes across a day's activities."""
    if len(activities) < 2:
        return 0
    return sum(
        estimate_travel_minutes(prev.latitude, prev.longitude, curr.latitude, curr.longitude)
        for prev, curr in zip(activities, activities[1:], strict=False)
    )


def optimize_route_order(activities: list[Activity]) -> list[Activity]:
    """Order activities to cut backtracking using nearest-neighbor + 2-opt polish.

    Keeps the first activity fixed as the day's starting anchor so morning plans
    stay predictable.
    """
    if len(activities) <= 2:
        return list(activities)

    remaining = list(activities[1:])
    ordered = [activities[0]]

    # Greedy nearest-neighbor pass
    while remaining:
        last = ordered[-1]
        nearest_idx = min(
            range(len(remaining)),
            key=lambda i: haversine_km(
                last.latitude, last.longitude, remaining[i].latitude, remaining[i].longitude
            ),
        )
        ordered.append(remaining.pop(nearest_idx))

    # Small 2-opt improvement pass (keeps index 0 fixed)
    if len(ordered) >= 4:
        improved = True
        while improved:
            improved = False
            best_dist = route_distance_km(ordered)
            for i in range(1, len(ordered) - 1):
                for j in range(i + 1, len(ordered)):
                    candidate = ordered[:i] + list(reversed(ordered[i : j + 1])) + ordered[j + 1 :]
                    cand_dist = route_distance_km(candidate)
                    if cand_dist + 0.05 < best_dist:
                        ordered = candidate
                        best_dist = cand_dist
                        improved = True
                        break
                if improved:
                    break

    return ordered


def hhmm_to_minutes(value: str) -> int:
    """Convert 'HH:MM' string into minutes since midnight."""
    return int(value[:2]) * 60 + int(value[3:])


def minutes_to_hhmm(total_minutes: int) -> str:
    """Convert minutes since midnight (clamped 0..1439) to 'HH:MM'."""
    clamped = max(0, min(1439, total_minutes))
    return f"{clamped // 60:02d}:{clamped % 60:02d}"


def reschedule_day_times(
    activities: list[Activity],
    day_start: str = "09:00",
    min_gap_minutes: int = 15,
) -> list[Activity]:
    """Recompute start/end times sequentially so reordered stops fit cleanly."""
    cursor = hhmm_to_minutes(day_start)
    result: list[Activity] = []
    prev: Activity | None = None

    for act in activities:
        if prev is not None:
            travel = estimate_travel_minutes(
                prev.latitude, prev.longitude, act.latitude, act.longitude
            )
            cursor += max(min_gap_minutes, travel)
            # Round up to next 5-minute mark for cleaner schedules
            cursor = int(math.ceil(cursor / 5.0) * 5)

        start = cursor
        end = start + act.duration_minutes
        if end > 21 * 60:
            # Cap softly inside evening window if tight; reality checker will report truthfully
            end = min(23 * 60 + 55, end)

        result.append(
            act.model_copy(
                update={
                    "start_time": minutes_to_hhmm(start),
                    "end_time": minutes_to_hhmm(max(start + 15, end)),
                }
            )
        )
        cursor = max(start + 15, end)
        prev = act

    return result
