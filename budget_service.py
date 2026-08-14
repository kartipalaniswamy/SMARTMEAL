"""
Service layer for budget tracking: weekly spending and projected upcoming spending.
"""

import uuid
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import func

from models.schedule import Schedule
from models.menu_item import MenuItem
from models.order_history import OrderHistory


def get_week_start(reference: date | None = None) -> date:
    """Return the Monday of the week containing `reference` (or today)."""
    ref = reference or date.today()
    return ref - timedelta(days=ref.weekday())


def get_actual_spending_for_week(db: Session, user_id: uuid.UUID, week_start_date: date) -> Decimal:
    """Sum of order_history amounts within the given week (Mon-Sun)."""
    week_end_date = week_start_date + timedelta(days=6)
    total = (
        db.query(func.coalesce(func.sum(OrderHistory.amount), 0))
        .filter(
            OrderHistory.user_id == user_id,
            OrderHistory.date >= week_start_date,
            OrderHistory.date <= week_end_date,
        )
        .scalar()
    )
    return Decimal(total)


def get_projected_spending_for_week(db: Session, user_id: uuid.UUID, week_start_date: date) -> Decimal:
    """Sum of menu item prices for all scheduled meals in the given week."""
    total = (
        db.query(func.coalesce(func.sum(MenuItem.price), 0))
        .join(Schedule, Schedule.menu_item_id == MenuItem.id)
        .filter(
            Schedule.user_id == user_id,
            Schedule.week_start_date == week_start_date,
        )
        .scalar()
    )
    return Decimal(total)


def get_budget_summary(db: Session, user_id: uuid.UUID, week_start_date: date | None = None) -> dict:
    """
    Returns a summary dict with:
      - current week's actual spending (from order_history)
      - current week's projected spending (from scheduled meals)
      - next week's projected spending (if schedules exist)
    """
    current_week = week_start_date or get_week_start()
    next_week = current_week + timedelta(days=7)

    return {
        "week_start_date": current_week,
        "weekly_spending": get_actual_spending_for_week(db, user_id, current_week),
        "projected_spending_current_week": get_projected_spending_for_week(db, user_id, current_week),
        "projected_spending_next_week": get_projected_spending_for_week(db, user_id, next_week),
    }


def get_average_weekly_spending(db: Session, user_id: uuid.UUID, num_weeks: int = 4) -> Decimal:
    """Average actual spending over the last `num_weeks` weeks (from order_history)."""
    start_date = get_week_start() - timedelta(weeks=num_weeks)
    total = (
        db.query(func.coalesce(func.sum(OrderHistory.amount), 0))
        .filter(
            OrderHistory.user_id == user_id,
            OrderHistory.date >= start_date,
        )
        .scalar()
    )
    total_decimal = Decimal(total)
    if num_weeks <= 0:
        return Decimal(0)
    return (total_decimal / num_weeks).quantize(Decimal("0.01"))
