"""
Budget Analysis Agent

Responsibilities:
- Analyze spending (current week actual + projected vs. historical average)
- Suggest cheaper alternatives from available menu items
"""

import json
from decimal import Decimal
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from agents.llm_config import get_llm
from agents.preference_agent import _extract_json
from schemas.ai import BudgetAnalysisResponse, SuggestedMeal


SYSTEM_PROMPT = """You are the Budget Analysis Agent for SmartMeal AI, a weekly meal \
scheduling platform. You receive a JSON object describing a user's current weekly \
spending, projected spending for the upcoming week, their historical average weekly \
spending, an optional budget limit, and a list of currently scheduled meals with prices, \
plus a list of cheaper available menu items that could replace expensive scheduled meals.

Your job:
1. Write 2-4 short, actionable insight sentences about the user's spending pattern \
(compare projected vs average vs budget limit; flag if projected spending exceeds the budget).
2. From the provided "cheaper_options" list, pick up to 3 good substitutions for the \
most expensive scheduled meals, each with a brief one-sentence reason.

Respond ONLY with valid JSON matching this schema, no markdown, no extra text:
{{
  "insights": ["string", ...],
  "cheaper_alternatives": [
    {{
      "day": "string",
      "meal_type": "string",
      "restaurant_name": "string",
      "food_name": "string",
      "estimated_price": number,
      "reason": "string"
    }}
  ]
}}
"""

USER_PROMPT = """Budget data (JSON):
{data}

Return the JSON response now."""


def run_budget_analysis(
    weekly_spending: Decimal,
    projected_spending: Decimal,
    average_weekly_spending: Decimal,
    budget_limit: Decimal | None,
    scheduled_meals: list[dict],
    cheaper_options: list[dict],
) -> BudgetAnalysisResponse:
    """
    scheduled_meals items: {{"day", "meal_type", "restaurant_name", "food_name", "price", "category"}}
    cheaper_options items: {{"restaurant_name", "food_name", "price", "category"}}
    """
    data = {
        "weekly_spending": float(weekly_spending),
        "projected_spending": float(projected_spending),
        "average_weekly_spending": float(average_weekly_spending),
        "budget_limit": float(budget_limit) if budget_limit is not None else None,
        "scheduled_meals": scheduled_meals,
        "cheaper_options": cheaper_options,
    }

    try:
        llm = get_llm()
        prompt = ChatPromptTemplate.from_messages(
            [("system", SYSTEM_PROMPT), ("user", USER_PROMPT)]
        )
        chain = prompt | llm | StrOutputParser()
        raw = chain.invoke({"data": json.dumps(data, default=str)})
        parsed = json.loads(_extract_json(raw))

        return BudgetAnalysisResponse(
            weekly_spending=weekly_spending,
            projected_spending=projected_spending,
            budget_limit=budget_limit,
            insights=parsed.get("insights", []),
            cheaper_alternatives=[
                SuggestedMeal(**alt) for alt in parsed.get("cheaper_alternatives", [])
            ],
        )
    except Exception:
        return BudgetAnalysisResponse(
            weekly_spending=weekly_spending,
            projected_spending=projected_spending,
            budget_limit=budget_limit,
            insights=_fallback_insights(weekly_spending, projected_spending, average_weekly_spending, budget_limit),
            cheaper_alternatives=_fallback_alternatives(scheduled_meals, cheaper_options),
        )


def _fallback_insights(
    weekly_spending: Decimal,
    projected_spending: Decimal,
    average_weekly_spending: Decimal,
    budget_limit: Decimal | None,
) -> list[str]:
    insights = []

    if budget_limit is not None and projected_spending > budget_limit:
        over = projected_spending - budget_limit
        insights.append(
            f"Your projected spending of ₹{projected_spending} exceeds your budget of "
            f"₹{budget_limit} by ₹{over}."
        )
    elif budget_limit is not None:
        insights.append(
            f"Your projected spending of ₹{projected_spending} is within your "
            f"₹{budget_limit} budget."
        )

    if average_weekly_spending > 0:
        if projected_spending > average_weekly_spending:
            insights.append(
                f"This week's projected spending (₹{projected_spending}) is higher than "
                f"your average of ₹{average_weekly_spending}."
            )
        else:
            insights.append(
                f"This week's projected spending (₹{projected_spending}) is at or below "
                f"your average of ₹{average_weekly_spending}."
            )

    if not insights:
        insights.append("Keep tracking your meals to get personalized budget insights.")

    return insights


def _fallback_alternatives(scheduled_meals: list[dict], cheaper_options: list[dict]) -> list[SuggestedMeal]:
    if not scheduled_meals or not cheaper_options:
        return []

    # Sort scheduled meals by price descending, suggest cheapest available options
    sorted_meals = sorted(scheduled_meals, key=lambda m: float(m.get("price", 0)), reverse=True)
    sorted_options = sorted(cheaper_options, key=lambda o: float(o.get("price", 0)))

    alternatives = []
    for meal, option in zip(sorted_meals[:3], sorted_options[:3]):
        if float(option.get("price", 0)) < float(meal.get("price", 0)):
            alternatives.append(
                SuggestedMeal(
                    day=meal.get("day", ""),
                    meal_type=meal.get("meal_type", ""),
                    restaurant_name=option.get("restaurant_name"),
                    food_name=option.get("food_name"),
                    estimated_price=option.get("price"),
                    reason=f"Cheaper alternative to {meal.get('food_name', 'your scheduled meal')}.",
                )
            )

    return alternatives
