"""Packing list & travel checklist generator derived from weather and itinerary."""

from __future__ import annotations

from typing import Any

from app.schemas import ChecklistItem, Itinerary, TripRequest


def generate_packing_checklist(
    request: TripRequest,
    itinerary: Itinerary,
    weather_days: list[dict[str, Any]] | None = None,
) -> list[ChecklistItem]:
    items: list[ChecklistItem] = [
        ChecklistItem(
            id="doc-id", category="Documents", label="Government photo ID (Aadhaar / Passport)",
            reason="Required for hotels, trains, and domestic flights.",
        ),
        ChecklistItem(
            id="doc-tickets", category="Documents", label="Offline copies of tickets & bookings",
            reason="Useful when mobile network is weak.",
        ),
        ChecklistItem(
            id="ess-powerbank", category="Essentials", label="Power bank & charging cables",
            reason=f"Long sightseeing days across {request.num_days} day(s).",
        ),
        ChecklistItem(
            id="ess-meds", category="Essentials", label="Personal medicines & basic first-aid",
            reason="Band-aids, pain relief, ORS, motion sickness tablets.",
        ),
        ChecklistItem(
            id="ess-water", category="Essentials", label="Reusable water bottle",
            reason="Reduces plastic waste and saves daily spend.",
        ),
        ChecklistItem(
            id="cloth-day", category="Clothing",
            label=f"Breathable outfits ({min(request.num_days + 1, 8)} sets)",
            reason=f"Covers {request.num_days} day(s) of {request.pace}-paced travel.",
        ),
        ChecklistItem(
            id="cloth-shoes", category="Clothing", label="Comfortable broken-in walking shoes",
            reason="Essential for exploring multiple stops daily.",
        ),
    ]

    categories = {a.category for d in itinerary.days for a in d.activities}
    has_outdoor = any(a.is_outdoor for d in itinerary.days for a in d.activities)

    if has_outdoor:
        items.append(
            ChecklistItem(
                id="out-sun", category="Outdoor", label="Sunscreen, sunglasses & cap",
                reason="Itinerary includes outdoor sightseeing stops.",
            )
        )
    if "culture" in categories:
        items.append(
            ChecklistItem(
                id="cult-modest", category="Clothing", label="Light shawl / modest layers",
                reason="Helpful for heritage sites and places of worship.",
            )
        )
    if "adventure" in categories or "nature" in categories:
        items.append(
            ChecklistItem(
                id="adv-grip", category="Outdoor", label="Grip footwear & small daypack",
                reason="Supports nature trails and viewpoints.",
            )
        )
    if "food" in categories:
        items.append(
            ChecklistItem(
                id="food-sanitizer", category="Essentials", label="Hand sanitizer & wet wipes",
                reason="Handy for street food and local markets.",
            )
        )

    # Weather-driven additions
    if weather_days:
        if any(w.get("is_rainy") for w in weather_days):
            items.append(
                ChecklistItem(
                    id="wx-rain", category="Weather Gear", label="Compact umbrella or light rain jacket",
                    reason="Forecast indicates rain probability on trip dates.",
                )
            )
            items.append(
                ChecklistItem(
                    id="wx-pouch", category="Weather Gear", label="Waterproof phone pouch",
                    reason="Keeps electronics safe during showers.",
                )
            )
        if any(float(w.get("temp_min_c", 20)) <= 12 for w in weather_days):
            items.append(
                ChecklistItem(
                    id="wx-warm", category="Weather Gear", label="Warm jacket / thermal layer",
                    reason="Forecast shows chilly mornings/evenings (<= 12°C).",
                )
            )
        if any(float(w.get("temp_max_c", 25)) >= 35 for w in weather_days):
            items.append(
                ChecklistItem(
                    id="wx-heat", category="Weather Gear", label="Electrolyte sachets & light cottons",
                    reason="Warm daytime temperatures (>= 35°C) expected.",
                )
            )

    if request.budget_tier == "budget":
        items.append(
            ChecklistItem(
                id="bud-cash", category="Money", label="Small-denomination INR cash + UPI ready",
                reason="Local autos, street food, and ticket counters often prefer cash/UPI.",
            )
        )

    return items
