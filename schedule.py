"""
Schedule model — represents a single meal slot in a user's weekly meal plan.
"""

import uuid
import enum
from sqlalchemy import Column, Date, DateTime, Enum, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from database.connection import Base


class DayOfWeek(str, enum.Enum):
    monday = "monday"
    tuesday = "tuesday"
    wednesday = "wednesday"
    thursday = "thursday"
    friday = "friday"
    saturday = "saturday"
    sunday = "sunday"


class MealType(str, enum.Enum):
    lunch = "lunch"
    dinner = "dinner"


class Schedule(Base):
    __tablename__ = "schedules"
    __table_args__ = (
        UniqueConstraint("user_id", "week_start_date", "day", "meal_type", name="uq_schedule_slot"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    day = Column(Enum(DayOfWeek, name="day_of_week"), nullable=False)
    meal_type = Column(Enum(MealType, name="meal_type"), nullable=False)
    restaurant_id = Column(UUID(as_uuid=True), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False)
    menu_item_id = Column(UUID(as_uuid=True), ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False)
    scheduled_time = Column(DateTime(timezone=True), nullable=False)
    week_start_date = Column(Date, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="schedules")
    restaurant = relationship("Restaurant", back_populates="schedules")
    menu_item = relationship("MenuItem", back_populates="schedules")

    def __repr__(self) -> str:
        return f"<Schedule id={self.id} user_id={self.user_id} day={self.day} meal_type={self.meal_type}>"
