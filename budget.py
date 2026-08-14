"""
Budget tracking API routes (Customer only).
"""

from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database.connection import get_db
from models.user import User
from auth.dependencies import get_current_customer
from services import budget_service

router = APIRouter(prefix="/budget", tags=["Budget"])


@router.get("/summary")
def get_budget_summary(
    week_start_date: date | None = Query(None, description="Defaults to the current week (Monday)"),
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """
    Returns weekly spending (actual, from order history) and projected
    spending (from scheduled meals) for the current and next week.
    """
    return budget_service.get_budget_summary(db, current_user.id, week_start_date)


@router.get("/average")
def get_average_spending(
    num_weeks: int = Query(4, ge=1, le=52),
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """Average actual weekly spending over the last `num_weeks` weeks."""
    avg = budget_service.get_average_weekly_spending(db, current_user.id, num_weeks)
    return {"num_weeks": num_weeks, "average_weekly_spending": avg}
