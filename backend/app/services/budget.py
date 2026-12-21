"""Deterministic INR budget estimator and optimizer.

All outputs are clearly labelled as estimates derived from transparent heuristics.
"""

from __future__ import annotations

import math

from app.schemas import (
    BudgetBreakdown,
    BudgetReport,
    BudgetSuggestion,
    BudgetTier,
    Itinerary,
    TripRequest,
)
from app.services.geo import route_distance_km

# Per-room nightly INR averages (assumes 2 travelers per room)
HOTEL_PER_ROOM_NIGHT_INR: dict[BudgetTier, float] = {
    "budget": 1800.0,
    "mid": 4200.0,
    "luxury": 11000.0,
}

# Daily food estimate per person (INR)
FOOD_PER_PERSON_DAY_INR: dict[BudgetTier, float] = {
    "budget": 650.0,
    "mid": 1350.0,
    "luxury": 3200.0,
}

# Round-trip intercity transport estimate per person (INR)
INTERCITY_PER_PERSON_INR: dict[BudgetTier, float] = {
    "budget": 2200.0,
    "mid": 5500.0,
    "luxury": 12000.0,
}

# Local transport rate per km per vehicle (INR; assumes 4 travelers per cab/auto group)
LOCAL_PER_KM_INR: dict[BudgetTier, float] = {
    "budget": 18.0,
    "mid": 28.0,
    "luxury": 48.0,
}

TIER_DOWNGRADE_MAP: dict[BudgetTier, BudgetTier | None] = {
    "luxury": "mid",
    "mid": "budget",
    "budget": None,
}

BUFFER_RATIO = 0.08  # 8% contingency buffer


def calculate_budget(request: TripRequest, itinerary: Itinerary) -> BudgetReport:
    """Compute an honest INR estimate breakdown and actionable savings ideas."""
    days = request.num_days
    nights = max(1, days - 1) if days > 1 else 1
    travelers = request.travelers
    tier = request.budget_tier
    rooms = math.ceil(travelers / 2)
    vehicles = math.ceil(travelers / 4)

    # Same-city trips shouldn't charge heavy intercity fares
    same_city = request.origin.strip().lower() == request.destination.strip().lower()

    accommodation = rooms * nights * HOTEL_PER_ROOM_NIGHT_INR[tier]
    food = travelers * days * FOOD_PER_PERSON_DAY_INR[tier]
    intercity = 0.0 if same_city else travelers * INTERCITY_PER_PERSON_INR[tier]

    total_local_km = sum(route_distance_km(day.activities) for day in itinerary.days)
    # Add a modest 10 km/day baseline for hotel-to-start/end rides
    total_local_km_effective = total_local_km + (10.0 * days)
    local_transport = total_local_km_effective * vehicles * LOCAL_PER_KM_INR[tier]

    # Sum activity ticket/experience costs (per traveler)
    activities_per_person = sum(
        act.estimated_cost_inr for day in itinerary.days for act in day.activities
    )
    activities_total = activities_per_person * travelers

    subtotal = accommodation + food + intercity + local_transport + activities_total
    buffer_inr = subtotal * BUFFER_RATIO
    total_estimated = round(subtotal + buffer_inr, 2)
    per_person = round(total_estimated / travelers, 2)
    difference = round(request.budget_inr - total_estimated, 2)
    within_budget = total_estimated <= request.budget_inr

    suggestions: list[BudgetSuggestion] = []
    if not within_budget:
        # 1. Downgrade hotel tier suggestion
        lower_tier = TIER_DOWNGRADE_MAP[tier]
        if lower_tier:
            hotel_saving = round(
                rooms * nights * (HOTEL_PER_ROOM_NIGHT_INR[tier] - HOTEL_PER_ROOM_NIGHT_INR[lower_tier]),
                0,
            )
            if hotel_saving > 0:
                suggestions.append(
                    BudgetSuggestion(
                        title=f"Switch stay from {tier} to {lower_tier} tier",
                        description=(
                            f"Choosing well-rated {lower_tier}-tier hotels or homestays "
                            f"instead of {tier} cuts stay cost significantly."
                        ),
                        estimated_savings_inr=hotel_saving,
                        category="accommodation",
                    )
                )

            # 2. Food tier optimization
            food_saving = round(
                travelers * days * (FOOD_PER_PERSON_DAY_INR[tier] - FOOD_PER_PERSON_DAY_INR[lower_tier]),
                0,
            )
            if food_saving > 0:
                suggestions.append(
                    BudgetSuggestion(
                        title="Mix local eateries with sit-down meals",
                        description=(
                            "Swapping one restaurant meal a day for hygienic local favorites "
                            "keeps the trip authentic and saves money."
                        ),
                        estimated_savings_inr=food_saving,
                        category="food",
                    )
                )

        # 3. Intercity transport suggestion (train/bus vs flight)
        if not same_city and tier != "budget":
            transit_saving = round(
                travelers * (INTERCITY_PER_PERSON_INR[tier] - INTERCITY_PER_PERSON_INR["budget"]),
                0,
            )
            if transit_saving > 0:
                suggestions.append(
                    BudgetSuggestion(
                        title="Book sleeper/AC train or advance bus tickets",
                        description="Switching to trains or early-bird fares lowers intercity costs.",
                        estimated_savings_inr=transit_saving,
                        category="intercity_transport",
                    )
                )

        # 4. Trim high-cost paid activities
        paid_acts = sorted(
            (act for day in itinerary.days for act in day.activities if act.estimated_cost_inr >= 400),
            key=lambda a: a.estimated_cost_inr,
            reverse=True,
        )
        if paid_acts:
            top_paid = paid_acts[:2]
            act_saving = round(sum(a.estimated_cost_inr for a in top_paid) * travelers, 0)
            names = ", ".join(a.name for a in top_paid)
            suggestions.append(
                BudgetSuggestion(
                    title="Replace top paid activities with free alternatives",
                    description=f"Replacing {names} with public viewpoints, markets, or walks saves money.",
                    estimated_savings_inr=act_saving,
                    category="activities",
                )
            )

        # 5. Shorten trip by 1 day if multi-day
        if days >= 3:
            one_day_cost = round(
                (rooms * HOTEL_PER_ROOM_NIGHT_INR[tier])
                + (travelers * FOOD_PER_PERSON_DAY_INR[tier])
                + ((total_local_km_effective / days) * vehicles * LOCAL_PER_KM_INR[tier]),
                0,
            )
            suggestions.append(
                BudgetSuggestion(
                    title=f"Shorten trip from {days} to {days - 1} days",
                    description="Dropping one night saves lodging, food, and local transit.",
                    estimated_savings_inr=one_day_cost,
                    category="duration",
                )
            )
    else:
        suggestions.append(
            BudgetSuggestion(
                title="Budget has comfortable headroom",
                description=(
                    f"Estimated cost leaves ~INR {difference:,.0f} cushion for souvenirs or upgrades."
                ),
                estimated_savings_inr=0.0,
                category="info",
            )
        )

    assumptions = [
        f"Accommodation assumes {rooms} room(s) (2 travelers/room) for {nights} night(s) at {tier}-tier average.",
        f"Food assumes INR {FOOD_PER_PERSON_DAY_INR[tier]:,.0f}/person/day ({tier} tier).",
        "Intercity transport is a round-trip heuristic estimate (0 if origin equals destination)."
        if same_city
        else f"Intercity transport assumes INR {INTERCITY_PER_PERSON_INR[tier]:,.0f}/person round-trip.",
        f"Local transport estimates ~{total_local_km_effective:.1f} km across {vehicles} vehicle(s).",
        f"Includes an {int(BUFFER_RATIO * 100)}% miscellaneous contingency buffer.",
        "All numbers are estimates only and must be verified against live booking quotes.",
    ]

    return BudgetReport(
        currency="INR",
        is_estimate=True,
        target_budget_inr=round(request.budget_inr, 2),
        total_estimated_inr=total_estimated,
        per_person_inr=per_person,
        difference_inr=difference,
        within_budget=within_budget,
        breakdown=BudgetBreakdown(
            accommodation_inr=round(accommodation, 2),
            food_inr=round(food, 2),
            intercity_transport_inr=round(intercity, 2),
            local_transport_inr=round(local_transport, 2),
            activities_inr=round(activities_total, 2),
            buffer_inr=round(buffer_inr, 2),
        ),
        suggestions=suggestions,
        assumptions=assumptions,
    )
