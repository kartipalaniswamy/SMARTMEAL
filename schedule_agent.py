"""
Schedule Recommendation Agent

Responsibilities:
- Analyze previous schedules
- Generate next week's meal plan suggestions
"""

import json
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from agents.llm_config import get_llm
from agents.preference_agent import _extract_json
from schemas.ai import ScheduleRecommendationResponse, SuggestedMeal


SYSTEM_PROMPT = """You are the Schedule Recommendation Agent for SmartMeal AI, a weekly \
meal scheduling platform. You receive a JSON object containing:
- "previous_weeks_schedules": a list of the user's past scheduled meals (day, meal_type, \
restaurant_name, food_name, category, price)
- "available_menu_items": a list of menu items currently available across restaurants \
(restaurant_name, food_name, category, price)
- "preferences": detected favorite foods, restaurants, and categories
- "budget_limit": an optional weekly budget limit in rupees

Your job:
1. Write a short 1-3 sentence summary of the recommended approach for next week \
(e.g. balance variety, respect budget, honor favorites).
2. Propose a list of suggested meals for next week — ideally covering multiple days \
and both lunch and dinner — choosing ONLY from "available_menu_items". Each suggestion \
should include a short one-sentence reason (e.g. "Matches your weekend Briyani preference" \
or "A budget-friendly option to balance spending").
3. If a budget_limit is given, try to keep the total estimated cost of suggestions \
within that limit.

Respond ONLY with valid JSON matching this schema, no markdown, no extra text:
{{
  "summary": "string",
  "suggested_meals": [
    {{
      "day": "string (e.g. monday)",
      "meal_type": "string (lunch or dinner)",
      "restaurant_name": "string",
      "food_name": "string",
      "estimated_price": number,
      "reason": "string"
    }}
  ]
}}
"""

USER_PROMPT = """Planning data (JSON):
{data}

Return the JSON response now."""


def run_schedule_recommendation(
    previous_weeks_schedules: list[dict],
    available_menu_items: list[dict],
    preferences: dict,
    budget_limit: float | None = None,
) -> ScheduleRecommendationResponse:
    """
    previous_weeks_schedules items: {{"day", "meal_type", "restaurant_name", "food_name", "category", "price"}}
    available_menu_items items: {{"restaurant_id", "menu_item_id", "restaurant_name", "food_name", "category", "price"}}
    preferences: output dict from preference_agent (favorite_foods, favorite_restaurants, favorite_categories)
    """
    data = {
        "previous_weeks_schedules": previous_weeks_schedules,
        "available_menu_items": available_menu_items,
        "preferences": preferences,
        "budget_limit": budget_limit,
    }

    try:
        llm = get_llm()
        prompt = ChatPromptTemplate.from_messages(
            [("system", SYSTEM_PROMPT), ("user", USER_PROMPT)]
        )
        chain = prompt | llm | StrOutputParser()
        raw = chain.invoke({"data": json.dumps(data, default=str)})
        parsed = json.loads(_extract_json(raw))

        suggested_meals = []
        for item in parsed.get("suggested_meals", []):
            matched = _match_menu_item(item, available_menu_items)
            suggested_meals.append(
                SuggestedMeal(
                    day=item.get("day", ""),
                    meal_type=item.get("meal_type", ""),
                    restaurant_id=matched.get("restaurant_id") if matched else None,
                    restaurant_name=item.get("restaurant_name"),
                    menu_item_id=matched.get("menu_item_id") if matched else None,
                    food_name=item.get("food_name"),
                    estimated_price=item.get("estimated_price"),
                    reason=item.get("reason"),
                )
            )

        return ScheduleRecommendationResponse(
            summary=parsed.get("summary", "Here's a recommended plan for next week."),
            suggested_meals=suggested_meals,
        )
    except Exception:
        return _fallback_recommendation(previous_weeks_schedules, available_menu_items, preferences)


def _match_menu_item(item: dict, available_menu_items: list[dict]) -> dict | None:
    """Find the menu item in available_menu_items matching the LLM's suggested food/restaurant name."""
    food_name = (item.get("food_name") or "").strip().lower()
    restaurant_name = (item.get("restaurant_name") or "").strip().lower()

    for menu_item in available_menu_items:
        if (menu_item.get("food_name") or "").strip().lower() == food_name and (
            menu_item.get("restaurant_name") or "").strip().lower() == restaurant_name:
            return menu_item

    # Fallback: match by food name only
    for menu_item in available_menu_items:
        if (menu_item.get("food_name") or "").strip().lower() == food_name:
            return menu_item

    return None


def _fallback_recommendation(
    previous_weeks_schedules: list[dict],
    available_menu_items: list[dict],
    preferences: dict,
) -> ScheduleRecommendationResponse:
    """
    Rule-based fallback: suggest the user's favorite available items across
    a spread of days, alternating lunch/dinner.
    """
    favorite_foods = set(preferences.get("favorite_foods", []))
    days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    meal_types = ["lunch", "dinner"]

    candidates = [
        m for m in available_menu_items if m.get("food_name") in favorite_foods
    ] or available_menu_items

    suggestions = []
    idx = 0
    for day in days[:4]:  # suggest a few days as a lightweight fallback
        for meal_type in meal_types:
            if idx >= len(candidates):
                break
            item = candidates[idx % len(candidates)]
            suggestions.append(
                SuggestedMeal(
                    day=day,
                    meal_type=meal_type,
                    restaurant_id=item.get("restaurant_id"),
                    restaurant_name=item.get("restaurant_name"),
                    menu_item_id=item.get("menu_item_id"),
                    food_name=item.get("food_name"),
                    estimated_price=item.get("price"),
                    reason="Based on your past favorites." if item.get("food_name") in favorite_foods
                    else "A popular available option.",
                )
            )
            idx += 1

    summary = (
        "Based on your history, here's a balanced plan featuring your favorite meals "
        "alongside some variety for next week."
        if previous_weeks_schedules
        else "Here are some starter meal suggestions to help you plan your first week."
    )

    return ScheduleRecommendationResponse(summary=summary, suggested_meals=suggestions)
