"""
Preference Analysis Agent

Responsibilities:
- Detect favorite foods (from order history + schedules)
- Detect favorite restaurants
- Surface category-level preferences (e.g. frequently orders briyani on weekends)
"""

import json
from collections import Counter
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from agents.llm_config import get_llm
from schemas.ai import PreferenceAnalysisResponse


SYSTEM_PROMPT = """You are the Preference Analysis Agent for SmartMeal AI, a weekly meal \
scheduling platform. You are given aggregated statistics about a user's past orders \
and scheduled meals (food names, restaurant names, categories, and counts).

Your job:
1. Identify the user's favorite foods (top items by frequency).
2. Identify the user's favorite restaurants.
3. Identify favorite food categories and any notable day-of-week patterns \
(e.g. "frequently orders Briyani on weekends").
4. Write 2-4 short, friendly insight sentences summarizing these preferences.

Respond ONLY with valid JSON matching this schema, no markdown, no extra text:
{{
  "favorite_foods": ["string", ...],
  "favorite_restaurants": ["string", ...],
  "favorite_categories": ["string", ...],
  "insights": ["string", ...]
}}
"""

USER_PROMPT = """User statistics (JSON):
{stats}

Return the JSON response now."""


def _build_stats(order_history: list[dict], schedules: list[dict]) -> dict:
    """
    Aggregate raw order history + schedule rows into counters for the LLM prompt.

    order_history items: {{"food_name": ..., "restaurant_name": ..., "category": ..., "date": ..., "day_of_week": ...}}
    schedules items: {{"food_name": ..., "restaurant_name": ..., "category": ..., "day": ..., "meal_type": ...}}
    """
    food_counter = Counter()
    restaurant_counter = Counter()
    category_counter = Counter()
    weekend_category_counter = Counter()

    weekend_days = {"saturday", "sunday"}

    for row in order_history + schedules:
        food_name = row.get("food_name")
        restaurant_name = row.get("restaurant_name")
        category = row.get("category")
        day = (row.get("day") or row.get("day_of_week") or "").lower()

        if food_name:
            food_counter[food_name] += 1
        if restaurant_name:
            restaurant_counter[restaurant_name] += 1
        if category:
            category_counter[category] += 1
            if day in weekend_days:
                weekend_category_counter[category] += 1

    return {
        "top_foods": food_counter.most_common(10),
        "top_restaurants": restaurant_counter.most_common(5),
        "top_categories": category_counter.most_common(10),
        "weekend_categories": weekend_category_counter.most_common(5),
        "total_records": len(order_history) + len(schedules),
    }


def run_preference_analysis(
    order_history: list[dict], schedules: list[dict]
) -> PreferenceAnalysisResponse:
    """
    Run the Preference Analysis Agent over the user's order history and schedule history.
    Returns a fallback (rule-based) response if the LLM call fails or data is too sparse.
    """
    stats = _build_stats(order_history, schedules)

    if stats["total_records"] == 0:
        return PreferenceAnalysisResponse(
            favorite_foods=[],
            favorite_restaurants=[],
            favorite_categories=[],
            insights=["Not enough order history yet to detect preferences. Start scheduling meals to get insights!"],
        )

    try:
        llm = get_llm()
        prompt = ChatPromptTemplate.from_messages(
            [("system", SYSTEM_PROMPT), ("user", USER_PROMPT)]
        )
        chain = prompt | llm | StrOutputParser()
        raw = chain.invoke({"stats": json.dumps(stats, default=str)})
        parsed = json.loads(_extract_json(raw))
        return PreferenceAnalysisResponse(**parsed)
    except Exception:
        # Rule-based fallback using the aggregated stats directly
        return PreferenceAnalysisResponse(
            favorite_foods=[name for name, _ in stats["top_foods"][:5]],
            favorite_restaurants=[name for name, _ in stats["top_restaurants"][:3]],
            favorite_categories=[cat for cat, _ in stats["top_categories"][:5]],
            insights=_fallback_insights(stats),
        )


def _fallback_insights(stats: dict) -> list[str]:
    insights = []
    if stats["top_foods"]:
        top_food, count = stats["top_foods"][0]
        insights.append(f"You order {top_food} most often ({count} times recorded).")
    if stats["weekend_categories"]:
        cat, count = stats["weekend_categories"][0]
        insights.append(f"You frequently order {cat} on weekends.")
    if stats["top_restaurants"]:
        rest, _ = stats["top_restaurants"][0]
        insights.append(f"{rest} appears to be one of your favorite restaurants.")
    if not insights:
        insights.append("Keep scheduling meals to build up your preference profile.")
    return insights


def _extract_json(text: str) -> str:
    """Extract a JSON object from LLM output that may contain markdown fences or extra text."""
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in LLM response")
    return text[start : end + 1]
