"""
AI Service Layer — single entry point for all AI-powered features.

Responsibilities:
- Gather data from the DB (order history, schedules, available menu items)
- Call the Preference, Budget, and Schedule Recommendation agents
- Compose their outputs into a unified AIRecommendationResponse
"""

import uuid
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session

from models.schedule import Schedule
from models.menu_item import MenuItem, AvailabilityStatus
from models.restaurant import Restaurant
from models.order_history import OrderHistory

from agents.preference_agent import run_preference_analysis
from agents.budget_agent import run_budget_analysis
from agents.schedule_agent import run_schedule_recommendation

from schemas.ai import AIRecommendationResponse
from services import budget_service


def _order_history_rows(db: Session, user_id: uuid.UUID, limit: int = 100) -> list[dict]:
    rows = (
        db.query(OrderHistory, MenuItem, Restaurant)
        .join(MenuItem, OrderHistory.menu_item_id == MenuItem.id)
        .join(Restaurant, MenuItem.restaurant_id == Restaurant.id)
        .filter(OrderHistory.user_id == user_id)
        .order_by(OrderHistory.date.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "food_name": menu_item.food_name,
            "restaurant_name": restaurant.name,
            "category": menu_item.category.value,
            "date": str(order.date),
            "day_of_week": order.date.strftime("%A").lower(),
            "price": float(order.amount),
        }
        for order, menu_item, restaurant in rows
    ]


def _schedule_rows(db: Session, user_id: uuid.UUID, limit_weeks: int = 4) -> list[dict]:
    cutoff = date.today() - timedelta(weeks=limit_weeks)
    rows = (
        db.query(Schedule, MenuItem, Restaurant)
        .join(MenuItem, Schedule.menu_item_id == MenuItem.id)
        .join(Restaurant, MenuItem.restaurant_id == Restaurant.id)
        .filter(Schedule.user_id == user_id, Schedule.week_start_date >= cutoff)
        .all()
    )
    return [
        {
            "day": schedule.day.value,
            "meal_type": schedule.meal_type.value,
            "restaurant_name": restaurant.name,
            "food_name": menu_item.food_name,
            "category": menu_item.category.value,
            "price": float(menu_item.price),
        }
        for schedule, menu_item, restaurant in rows
    ]


def _current_week_scheduled_meals(db: Session, user_id: uuid.UUID, week_start_date: date) -> list[dict]:
    rows = (
        db.query(Schedule, MenuItem, Restaurant)
        .join(MenuItem, Schedule.menu_item_id == MenuItem.id)
        .join(Restaurant, MenuItem.restaurant_id == Restaurant.id)
        .filter(Schedule.user_id == user_id, Schedule.week_start_date == week_start_date)
        .all()
    )
    return [
        {
            "day": schedule.day.value,
            "meal_type": schedule.meal_type.value,
            "restaurant_name": restaurant.name,
            "food_name": menu_item.food_name,
            "category": menu_item.category.value,
            "price": float(menu_item.price),
        }
        for schedule, menu_item, restaurant in rows
    ]


def _available_menu_items(db: Session, max_price: Decimal | None = None) -> list[dict]:
    query = (
        db.query(MenuItem, Restaurant)
        .join(Restaurant, MenuItem.restaurant_id == Restaurant.id)
        .filter(MenuItem.availability == AvailabilityStatus.available, Restaurant.is_active.is_(True))
    )
    if max_price is not None:
        query = query.filter(MenuItem.price <= max_price)

    rows = query.all()
    return [
        {
            "restaurant_id": str(menu_item.restaurant_id),
            "menu_item_id": str(menu_item.id),
            "restaurant_name": restaurant.name,
            "food_name": menu_item.food_name,
            "category": menu_item.category.value,
            "price": float(menu_item.price),
        }
        for menu_item, restaurant in rows
    ]


def generate_ai_recommendations(
    db: Session, user_id: uuid.UUID, budget_limit: Decimal | None = None
) -> AIRecommendationResponse:
    """
    Run all three AI agents and compose a unified recommendation response.
    """
    today = date.today()
    current_week_start = budget_service.get_week_start(today)

    # --- Gather data ---
    order_history = _order_history_rows(db, user_id)
    past_schedules = _schedule_rows(db, user_id)
    available_menu_items = _available_menu_items(db)
    current_week_meals = _current_week_scheduled_meals(db, user_id, current_week_start)

    # --- 1. Preference Analysis Agent ---
    preference_result = run_preference_analysis(order_history, past_schedules)

    # --- 2. Budget Analysis Agent ---
    budget_summary = budget_service.get_budget_summary(db, user_id, current_week_start)
    average_weekly_spending = budget_service.get_average_weekly_spending(db, user_id)

    cheaper_options = [
        item for item in available_menu_items
        if budget_limit is None or Decimal(str(item["price"])) < budget_limit
    ]

    budget_result = run_budget_analysis(
        weekly_spending=budget_summary["weekly_spending"],
        projected_spending=budget_summary["projected_spending_current_week"],
        average_weekly_spending=average_weekly_spending,
        budget_limit=budget_limit,
        scheduled_meals=current_week_meals,
        cheaper_options=cheaper_options,
    )

    # --- 3. Schedule Recommendation Agent ---
    schedule_result = run_schedule_recommendation(
        previous_weeks_schedules=past_schedules,
        available_menu_items=available_menu_items,
        preferences=preference_result.model_dump(),
        budget_limit=float(budget_limit) if budget_limit is not None else None,
    )

    # --- Compose combined message ---
    combined_message = _build_combined_message(preference_result, budget_result, schedule_result)

    return AIRecommendationResponse(
        schedule_recommendation=schedule_result,
        budget_analysis=budget_result,
        preference_analysis=preference_result,
        combined_message=combined_message,
    )


def _build_combined_message(preference_result, budget_result, schedule_result) -> str:
    parts = [schedule_result.summary]

    if preference_result.insights:
        parts.append(preference_result.insights[0])

    if budget_result.insights:
        parts.append(budget_result.insights[0])

    return " ".join(parts)
