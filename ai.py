"""
Pydantic schemas for AI module: recommendations, budget analysis, preferences.
"""

import uuid
from decimal import Decimal
from pydantic import BaseModel


class SuggestedMeal(BaseModel):
    day: str
    meal_type: str
    restaurant_id: uuid.UUID | None = None
    restaurant_name: str | None = None
    menu_item_id: uuid.UUID | None = None
    food_name: str | None = None
    estimated_price: Decimal | None = None
    reason: str | None = None


class ScheduleRecommendationResponse(BaseModel):
    summary: str
    suggested_meals: list[SuggestedMeal] = []


class BudgetAnalysisResponse(BaseModel):
    weekly_spending: Decimal
    projected_spending: Decimal
    budget_limit: Decimal | None = None
    insights: list[str] = []
    cheaper_alternatives: list[SuggestedMeal] = []


class PreferenceAnalysisResponse(BaseModel):
    favorite_foods: list[str] = []
    favorite_restaurants: list[str] = []
    favorite_categories: list[str] = []
    insights: list[str] = []


class AIRecommendationRequest(BaseModel):
    budget_limit: Decimal | None = None


class AIRecommendationResponse(BaseModel):
    schedule_recommendation: ScheduleRecommendationResponse
    budget_analysis: BudgetAnalysisResponse
    preference_analysis: PreferenceAnalysisResponse
    combined_message: str
