"""
Weekly meal schedule API routes (Customer only).
"""

import uuid
from datetime import date
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from database.connection import get_db
from models.user import User
from schemas.schedule import (
    ScheduleCreate,
    ScheduleUpdate,
    ScheduleOut,
    ScheduleDetailOut,
    RepeatWeekRequest,
    WeeklyScheduleResponse,
)
from auth.dependencies import get_current_user, get_current_customer
from services import schedule_service

router = APIRouter(prefix="/schedules", tags=["Schedules"])


@router.post("", response_model=ScheduleOut, status_code=status.HTTP_201_CREATED)
def create_or_update_schedule(
    data: ScheduleCreate,
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """Create or update a meal slot for a given day/meal_type/week."""
    return schedule_service.create_or_update_schedule(db, current_user.id, data)


@router.get("/week", response_model=WeeklyScheduleResponse)
def get_weekly_schedule(
    week_start_date: date,
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """Get all scheduled meals for a given week (week_start_date = Monday)."""
    schedules = schedule_service.get_weekly_schedule(db, current_user.id, week_start_date)
    return WeeklyScheduleResponse(week_start_date=week_start_date, schedules=schedules)


@router.get("/weeks", response_model=list[date])
def get_my_weeks(
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """List all week_start_dates the user has schedules for (most recent first)."""
    return schedule_service.list_user_weeks(db, current_user.id)


@router.post("/repeat-last-week", response_model=list[ScheduleDetailOut])
def repeat_last_week(
    data: RepeatWeekRequest,
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """Copy a previous week's schedule into a target week."""
    return schedule_service.repeat_last_week(
        db, current_user.id, data.source_week_start_date, data.target_week_start_date
    )


@router.put("/{schedule_id}", response_model=ScheduleOut)
def update_schedule(
    schedule_id: uuid.UUID,
    data: ScheduleUpdate,
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    return schedule_service.update_schedule(db, schedule_id, current_user.id, data)


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_schedule(
    schedule_id: uuid.UUID,
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    schedule_service.delete_schedule(db, schedule_id, current_user.id)
