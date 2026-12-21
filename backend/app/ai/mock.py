"""Zero-cost Mock LLM provider.

Produces deterministic, clearly marked `[MOCK]` placeholder itineraries so the
entire platform works out-of-the-box without any API key or internet access.
"""

from __future__ import annotations

import hashlib
import json
from datetime import timedelta
from typing import Any

from app.ai.base import LLMClient
from app.schemas import Issue, Itinerary, TripRequest
from app.services.geo import hhmm_to_minutes, minutes_to_hhmm

# Reference coordinates for popular Indian & global cities (fallback uses Jaipur center)
CITY_COORDS: dict[str, tuple[float, float]] = {
    "jaipur": (26.9124, 75.7873),
    "goa": (15.4909, 73.8278),
    "delhi": (28.6139, 77.2090),
    "new delhi": (28.6139, 77.2090),
    "mumbai": (19.0760, 72.8777),
    "bengaluru": (12.9716, 77.5946),
    "bangalore": (12.9716, 77.5946),
    "manali": (32.2396, 77.1887),
    "rishikesh": (30.0869, 78.2676),
    "udaipur": (24.5854, 73.7125),
    "varanasi": (25.3176, 82.9739),
    "kochi": (9.9312, 76.2673),
    "pondicherry": (11.9416, 79.8083),
    "shimla": (31.1048, 77.1734),
    "agra": (27.1767, 78.0081),
    "leh": (34.1526, 77.5771),
    "mysuru": (12.2958, 76.6394),
    "darjeeling": (27.0410, 88.2663),
    "munnar": (10.0889, 77.0595),
    "paris": (48.8566, 2.3522),
    "tokyo": (35.6762, 139.6503),
    "bangkok": (13.7563, 100.5018),
    "bali": (-8.4095, 115.1889),
}

# Slot templates keep realistic travel buffers inside 08:00-21:00
SLOT_TEMPLATES: dict[str, list[tuple[str, str, int, str, bool]]] = {
    "relaxed": [
        ("09:30", "11:30", 120, "Morning Heritage Walk", True),
        ("12:30", "14:00", 90, "Local Lunch Spot", False),
        ("15:30", "17:30", 120, "Scenic Viewpoint & Gardens", True),
    ],
    "balanced": [
        ("09:00", "10:45", 105, "Iconic Landmark", True),
        ("11:30", "13:00", 90, "Cultural Museum & Gallery", False),
        ("13:45", "15:00", 75, "Regional Cafe & Lunch", False),
        ("16:00", "17:45", 105, "Local Bazaar & Sunset Point", True),
    ],
    "packed": [
        ("08:30", "10:00", 90, "Sunrise Monument Visit", True),
        ("10:45", "12:15", 90, "Historical Quarter Tour", True),
        ("13:00", "14:15", 75, "Authentic Thali Lunch", False),
        ("15:00", "16:30", 90, "Craft Museum & Workshop", False),
        ("17:15", "18:45", 90, "Lakeside / Park Stroll", True),
    ],
}

CATEGORY_BY_SLOT = ["sightseeing", "culture", "food", "shopping", "nature"]

ACTIVITY_COST_BY_TIER = {
    "budget": 150.0,
    "mid": 350.0,
    "luxury": 900.0,
}

DAY_THEMES = [
    "Old Town & Classics",
    "Culture, Crafts & Flavors",
    "Hidden Corners & Nature",
    "Local Markets & Leisure",
    "Panorama & Farewell",
]


def _base_coords(city: str) -> tuple[float, float]:
    key = city.strip().lower()
    if key in CITY_COORDS:
        return CITY_COORDS[key]
    # Deterministic offset in India region for unknown cities
    digest = hashlib.md5(key.encode("utf-8")).hexdigest()
    lat = 20.0 + (int(digest[:4], 16) % 1000) / 100.0
    lon = 74.0 + (int(digest[4:8], 16) % 1000) / 100.0
    return (round(lat, 4), round(lon, 4))


class MockLLMClient(LLMClient):
    """Deterministic mock LLM clearly tagging generated stops with `[MOCK]`."""

    provider_name = "mock"

    def generate_itinerary_json(
        self,
        request: TripRequest,
        *,
        verified_places: list[dict[str, Any]] | None = None,
        weather_hint: str | None = None,
        feedback: str | None = None,
    ) -> str:
        base_lat, base_lon = _base_coords(request.destination)
        slots = SLOT_TEMPLATES[request.pace]
        tier_cost = ACTIVITY_COST_BY_TIER[request.budget_tier]
        interests = request.interests or ["sightseeing", "food"]

        verified_pool = list(verified_places or [])
        v_idx = 0
        days: list[dict[str, Any]] = []

        for day_idx in range(request.num_days):
            day_num = day_idx + 1
            current_date = request.start_date + timedelta(days=day_idx)
            theme = DAY_THEMES[day_idx % len(DAY_THEMES)]
            activities: list[dict[str, Any]] = []

            for slot_idx, (start_t, end_t, duration, label, is_outdoor) in enumerate(slots):
                # Keep daily coordinates closely clustered so mock routes are realistic
                lat = round(base_lat + (day_idx * 0.006) + (slot_idx * 0.004), 5)
                lon = round(base_lon + (day_idx * 0.005) + (slot_idx * 0.003), 5)
                interest_tag = interests[(day_idx + slot_idx) % len(interests)].title()

                use_verified = v_idx < len(verified_pool)
                if use_verified:
                    place = verified_pool[v_idx]
                    v_idx += 1
                    name = str(place.get("name", f"{request.destination} Stop"))
                    lat = float(place.get("latitude", lat))
                    lon = float(place.get("longitude", lon))
                    source = "verified"
                    desc = f"Point of interest from OpenStreetMap near {request.destination}."
                    is_outdoor = bool(place.get("is_outdoor", is_outdoor))
                else:
                    name = f"[MOCK] {request.destination} {label} ({interest_tag})"
                    source = "ai_suggested"
                    desc = (
                        f"Placeholder {interest_tag.lower()} experience generated in offline mock mode. "
                        "Configure Gemini or Ollama for real AI suggestions."
                    )

                category = CATEGORY_BY_SLOT[slot_idx % len(CATEGORY_BY_SLOT)]
                cost = round(tier_cost * (1.2 if category == "food" else 0.8), 0)

                activities.append(
                    {
                        "id": f"d{day_num}-a{slot_idx + 1}",
                        "name": name,
                        "category": category,
                        "description": desc,
                        "start_time": start_t,
                        "end_time": end_t,
                        "duration_minutes": duration,
                        "estimated_cost_inr": cost,
                        "cost_label": "estimate",
                        "latitude": lat,
                        "longitude": lon,
                        "is_outdoor": is_outdoor,
                        "source": source,
                        "tips": (
                            "Weather hint noted; carry umbrella or swap indoors if needed."
                            if weather_hint and is_outdoor
                            else "Confirm opening hours locally before visiting."
                        ),
                    }
                )

            days.append(
                {
                    "day_number": day_num,
                    "date": current_date.isoformat(),
                    "theme": theme,
                    "activities": activities,
                    "weather_note": weather_hint if day_idx == 0 else None,
                }
            )

        payload = {
            "title": f"{request.num_days}-Day {request.destination} Trip",
            "destination": request.destination,
            "summary": (
                f"A {request.pace} {request.num_days}-day {request.budget_tier}-tier plan "
                f"for {request.travelers} traveler(s) focused on {', '.join(interests[:3])}. "
                "Generated in offline mock mode (no API key required)."
            ),
            "days": days,
            "generated_by": "mock",
            "notice": (
                "Mock mode active: items tagged [MOCK] are placeholders. "
                "Add a free Gemini API key or run Ollama to generate real AI itineraries."
            ),
        }
        return json.dumps(payload)

    def repair_itinerary_json(
        self,
        request: TripRequest,
        itinerary: Itinerary,
        issues: list[Issue],
    ) -> str:
        """Deterministically fix tight gaps or out-of-window times in mock mode."""
        repaired = itinerary.model_copy(deep=True)
        for day in repaired.days:
            cursor = 9 * 60
            new_acts = []
            for act in day.activities:
                start = max(cursor, 8 * 60 + 30)
                end = start + act.duration_minutes
                if end > 20 * 60 + 30:
                    continue
                new_acts.append(
                    act.model_copy(
                        update={
                            "start_time": minutes_to_hhmm(start),
                            "end_time": minutes_to_hhmm(end),
                        }
                    )
                )
                cursor = end + 40
            day.activities = new_acts
        return repaired.model_dump_json()

    def generate_companion_patch_json(
        self,
        request: TripRequest,
        itinerary: Itinerary,
        instruction: str,
    ) -> str:
        """Parse simple natural-language intents into a deterministic patch."""
        text = instruction.lower()
        target_day = 1
        for d in itinerary.days:
            if f"day {d.day_number}" in text or f"day{d.day_number}" in text:
                target_day = d.day_number
                break

        day = next((d for d in itinerary.days if d.day_number == target_day), itinerary.days[0])
        base_lat, base_lon = _base_coords(request.destination)
        if day.activities:
            last = day.activities[-1]
            start_min = min(hhmm_to_minutes(last.end_time) + 45, 19 * 60)
            base_lat = round(last.latitude + 0.004, 5)
            base_lon = round(last.longitude + 0.004, 5)
        else:
            start_min = 10 * 60
        end_min = min(start_min + 75, 20 * 60 + 45)

        if ("remove" in text or "delete" in text or "drop" in text) and day.activities:
            # Remove matching keyword or last activity
            chosen = day.activities[-1]
            for act in day.activities:
                if any(tok in act.name.lower() for tok in text.split() if len(tok) > 3):
                    chosen = act
                    break
            return json.dumps(
                {
                    "assistant_message": (
                        f"[MOCK] Removed '{chosen.name}' from Day {day.day_number} "
                        "to keep your day lighter."
                    ),
                    "operations": [
                        {
                            "op": "remove",
                            "day_number": day.day_number,
                            "activity_id": chosen.id,
                            "reason": f"User asked: {instruction[:100]}",
                        }
                    ],
                }
            )

        if ("move" in text or "shift" in text) and day.activities and len(itinerary.days) > 1:
            dest_day = 2 if day.day_number == 1 else 1
            for d in itinerary.days:
                if f"to day {d.day_number}" in text:
                    dest_day = d.day_number
                    break
            chosen = day.activities[-1]
            return json.dumps(
                {
                    "assistant_message": (
                        f"[MOCK] Moved '{chosen.name}' from Day {day.day_number} to Day {dest_day}."
                    ),
                    "operations": [
                        {
                            "op": "move",
                            "day_number": day.day_number,
                            "target_day_number": dest_day,
                            "activity_id": chosen.id,
                            "reason": "Rebalanced per user request.",
                        }
                    ],
                }
            )

        if ("replace" in text or "swap" in text) and day.activities:
            chosen = day.activities[-1]
            replacement_name = f"[MOCK] Indoor Cafe & Craft Experience ({request.destination})"
            if "food" in text or "dinner" in text or "cafe" in text:
                category = "food"
                is_outdoor = False
                replacement_name = f"[MOCK] Local Heritage Dinner in {request.destination}"
            elif "museum" in text or "indoor" in text:
                category = "culture"
                is_outdoor = False
                replacement_name = f"[MOCK] {request.destination} Indoor Art & History Gallery"
            else:
                category = "sightseeing"
                is_outdoor = False
            return json.dumps(
                {
                    "assistant_message": (
                        f"[MOCK] Replaced '{chosen.name}' with '{replacement_name}' on Day {day.day_number}."
                    ),
                    "operations": [
                        {
                            "op": "replace",
                            "day_number": day.day_number,
                            "activity_id": chosen.id,
                            "activity": {
                                "id": f"{chosen.id}-r",
                                "name": replacement_name,
                                "category": category,
                                "description": "Suggested replacement created in mock companion mode.",
                                "start_time": chosen.start_time,
                                "end_time": chosen.end_time,
                                "duration_minutes": chosen.duration_minutes,
                                "estimated_cost_inr": chosen.estimated_cost_inr,
                                "cost_label": "estimate",
                                "latitude": chosen.latitude,
                                "longitude": chosen.longitude,
                                "is_outdoor": is_outdoor,
                                "source": "ai_suggested",
                                "tips": "Mock suggestion — verify locally.",
                            },
                            "reason": "Swapped per user instruction.",
                        }
                    ],
                }
            )

        # Default: add a relevant stop
        if "cafe" in text or "food" in text or "restaurant" in text or "street food" in text:
            cat, label, outdoor = "food", "Local Street Food & Cafe Walk", False
        elif "sunset" in text or "park" in text or "nature" in text:
            cat, label, outdoor = "nature", "Quiet Sunset Viewpoint", True
        elif "museum" in text or "indoor" in text or "art" in text:
            cat, label, outdoor = "culture", "Boutique Museum & Gallery", False
        else:
            cat, label, outdoor = "sightseeing", "Curated Local Highlight", True

        new_id = f"d{day.day_number}-add-{len(day.activities) + 1}"
        return json.dumps(
            {
                "assistant_message": (
                    f"[MOCK] Added '[MOCK] {request.destination} {label}' to Day {day.day_number}."
                ),
                "operations": [
                    {
                        "op": "add",
                        "day_number": day.day_number,
                        "activity": {
                            "id": new_id,
                            "name": f"[MOCK] {request.destination} {label}",
                            "category": cat,
                            "description": "Added via AI Travel Companion (mock mode).",
                            "start_time": minutes_to_hhmm(start_min),
                            "end_time": minutes_to_hhmm(end_min),
                            "duration_minutes": max(15, end_min - start_min),
                            "estimated_cost_inr": ACTIVITY_COST_BY_TIER[request.budget_tier],
                            "cost_label": "estimate",
                            "latitude": base_lat,
                            "longitude": base_lon,
                            "is_outdoor": outdoor,
                            "source": "ai_suggested",
                            "tips": "Confirm timing locally before going.",
                        },
                        "reason": f"User asked: {instruction[:100]}",
                    }
                ],
            }
        )

    def generate_hidden_gems_json(
        self,
        destination: str,
        interests: list[str],
    ) -> str:
        focus = ", ".join(interests[:3]) if interests else "local culture and food"
        return json.dumps(
            {
                "hidden_gems": [
                    {
                        "name": f"[MOCK] {destination} Artisan Courtyard",
                        "category": "culture",
                        "why_special": f"Tucked-away lane great for {focus} without peak crowds.",
                        "best_time": "Early morning (08:30-10:30)",
                        "estimated_cost_inr": 200,
                        "source": "ai_suggested",
                    },
                    {
                        "name": f"[MOCK] Rooftop Sunset Chai Terrace ({destination})",
                        "category": "food",
                        "why_special": "Quiet neighborhood rooftop with skyline views.",
                        "best_time": "Golden hour (17:00-18:30)",
                        "estimated_cost_inr": 250,
                        "source": "ai_suggested",
                    },
                    {
                        "name": f"[MOCK] Old Stepwell / Heritage Walk ({destination})",
                        "category": "sightseeing",
                        "why_special": "Less-visited historic architecture ideal for photography.",
                        "best_time": "Morning",
                        "estimated_cost_inr": 100,
                        "source": "ai_suggested",
                    },
                ],
                "alternative_destinations": [
                    {
                        "name": "Bundi, Rajasthan",
                        "vibe": "Quieter blue-lane heritage town with stepwells",
                        "why_consider": "Similar charm to big cities at lower stay estimates.",
                        "source": "ai_suggested",
                    },
                    {
                        "name": "Coonoor, Tamil Nadu",
                        "vibe": "Calm tea-garden hill station",
                        "why_consider": "Less crowded alternative to Ooty with scenic trails.",
                        "source": "ai_suggested",
                    },
                    {
                        "name": "Gokarna, Karnataka",
                        "vibe": "Laid-back coastal cliffs and beaches",
                        "why_consider": "Budget-friendly alternative to busy party beaches.",
                        "source": "ai_suggested",
                    },
                ],
            }
        )
