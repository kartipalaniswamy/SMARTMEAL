"""
Service layer for Schedule (weekly meal planner) operations, including
the "Repeat Last Week" feature.
"""

import uuid
from datetime import date, timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from models.schedule import Schedule
from models.menu_item import MenuItem
from models.restaurant import Restaurant
from schemas.schedule import ScheduleCreate, ScheduleUpdate, ScheduleDetailOut


def _to_detail(schedule: Schedule, db: Session) -> ScheduleDetailOut:
    menu_item = db.query(MenuItem).filter(MenuItem.id == schedule.menu_item_id).first()
    restaurant = db.query(Restaurant).filter(Restaurant.id == schedule.restaurant_id).first()

    return ScheduleDetailOut(
        id=schedule.id,
        user_id=schedule.user_id,
        day=schedule.day,
        meal_type=schedule.meal_type,
        restaurant_id=schedule.restaurant_id,
        menu_item_id=schedule.menu_item_id,
        scheduled_time=schedule.scheduled_time,
        week_start_date=schedule.week_start_date,
        created_at=schedule.created_at,
        updated_at=schedule.updated_at,
        restaurant_name=restaurant.name if restaurant else None,
        food_name=menu_item.food_name if menu_item else None,
        price=menu_item.price if menu_item else None,
    )


def create_or_update_schedule(db: Session, user_id: uuid.UUID, data: ScheduleCreate) -> Schedule:
    """
    Upsert a schedule slot for a given user/week/day/meal_type combination.
    If a slot already exists for that (user, week_start_date, day, meal_type), it's updated.
    """
    # Validate referenced restaurant + menu item exist and are linked correctly
    menu_item = db.query(MenuItem).filter(MenuItem.id == data.menu_item_id).first()
    if not menu_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    if menu_item.restaurant_id != data.restaurant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Menu item does not belong to the specified restaurant",
        )

    existing = (
        db.query(Schedule)
        .filter(
            Schedule.user_id == user_id,
            Schedule.week_start_date == data.week_start_date,
            Schedule.day == data.day,
            Schedule.meal_type == data.meal_type,
        )
        .first()
    )

    if existing:
        existing.restaurant_id = data.restaurant_id
        existing.menu_item_id = data.menu_item_id
        existing.scheduled_time = data.scheduled_time
        db.commit()
        db.refresh(existing)
        return existing

    schedule = Schedule(
        user_id=user_id,
        day=data.day,
        meal_type=data.meal_type,
        restaurant_id=data.restaurant_id,
        menu_item_id=data.menu_item_id,
        scheduled_time=data.scheduled_time,
        week_start_date=data.week_start_date,
    )
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return schedule


def get_schedule(db: Session, schedule_id: uuid.UUID, user_id: uuid.UUID) -> Schedule:
    schedule = (
        db.query(Schedule)
        .filter(Schedule.id == schedule_id, Schedule.user_id == user_id)
        .first()
    )
    if not schedule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found")
    return schedule


def get_weekly_schedule(db: Session, user_id: uuid.UUID, week_start_date: date) -> list[ScheduleDetailOut]:
    schedules = (
        db.query(Schedule)
        .filter(Schedule.user_id == user_id, Schedule.week_start_date == week_start_date)
        .all()
    )
    return [_to_detail(s, db) for s in schedules]


def list_user_weeks(db: Session, user_id: uuid.UUID) -> list[date]:
    """Return distinct week_start_dates the user has schedules for, most recent first."""
    rows = (
        db.query(Schedule.week_start_date)
        .filter(Schedule.user_id == user_id)
        .distinct()
        .order_by(Schedule.week_start_date.desc())
        .all()
    )
    return [r[0] for r in rows]


def update_schedule(db: Session, schedule_id: uuid.UUID, user_id: uuid.UUID, data: ScheduleUpdate) -> Schedule:
    schedule = get_schedule(db, schedule_id, user_id)

    update_data = data.model_dump(exclude_unset=True)

    if "menu_item_id" in update_data or "restaurant_id" in update_data:
        new_menu_item_id = update_data.get("menu_item_id", schedule.menu_item_id)
        new_restaurant_id = update_data.get("restaurant_id", schedule.restaurant_id)
        menu_item = db.query(MenuItem).filter(MenuItem.id == new_menu_item_id).first()
        if not menu_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
        if menu_item.restaurant_id != new_restaurant_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Menu item does not belong to the specified restaurant",
            )

    for field, value in update_data.items():
        setattr(schedule, field, value)

    db.commit()
    db.refresh(schedule)
    return schedule


def delete_schedule(db: Session, schedule_id: uuid.UUID, user_id: uuid.UUID) -> None:
    schedule = get_schedule(db, schedule_id, user_id)
    db.delete(schedule)
    db.commit()


def repeat_last_week(
    db: Session, user_id: uuid.UUID, source_week_start_date: date, target_week_start_date: date
) -> list[ScheduleDetailOut]:
    """
    Copy all schedule entries from `source_week_start_date` to `target_week_start_date`
    for the given user. Overwrites any existing entries in the target week for the
    same (day, meal_type) slots.
    """
    source_schedules = (
        db.query(Schedule)
        .filter(Schedule.user_id == user_id, Schedule.week_start_date == source_week_start_date)
        .all()
    )

    if not source_schedules:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No schedules found for the source week",
        )

    day_offset = (target_week_start_date - source_week_start_date).days

    created_or_updated: list[Schedule] = []

    for src in source_schedules:
        new_scheduled_time = src.scheduled_time + timedelta(days=day_offset)

        existing = (
            db.query(Schedule)
            .filter(
                Schedule.user_id == user_id,
                Schedule.week_start_date == target_week_start_date,
                Schedule.day == src.day,
                Schedule.meal_type == src.meal_type,
            )
            .first()
        )

        if existing:
            existing.restaurant_id = src.restaurant_id
            existing.menu_item_id = src.menu_item_id
            existing.scheduled_time = new_scheduled_time
            created_or_updated.append(existing)
        else:
            new_schedule = Schedule(
                user_id=user_id,
                day=src.day,
                meal_type=src.meal_type,
                restaurant_id=src.restaurant_id,
                menu_item_id=src.menu_item_id,
                scheduled_time=new_scheduled_time,
                week_start_date=target_week_start_date,
            )
            db.add(new_schedule)
            created_or_updated.append(new_schedule)

    db.commit()
    for s in created_or_updated:
        db.refresh(s)

    return [_to_detail(s, db) for s in created_or_updated]
