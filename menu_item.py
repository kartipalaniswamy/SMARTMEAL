"""
MenuItem model.
"""

import uuid
import enum
from sqlalchemy import Column, String, Numeric, Enum, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from database.connection import Base


class MenuCategory(str, enum.Enum):
    briyani = "briyani"
    meals = "meals"
    tiffin = "tiffin"
    snacks = "snacks"
    beverages = "beverages"
    desserts = "desserts"
    chinese = "chinese"
    south_indian = "south_indian"
    north_indian = "north_indian"
    other = "other"


class AvailabilityStatus(str, enum.Enum):
    available = "available"
    unavailable = "unavailable"


class MenuItem(Base):
    __tablename__ = "menu_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    restaurant_id = Column(UUID(as_uuid=True), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False)
    food_name = Column(String(200), nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    category = Column(Enum(MenuCategory, name="menu_category"), nullable=False, default=MenuCategory.other)
    availability = Column(
        Enum(AvailabilityStatus, name="availability_status"),
        nullable=False,
        default=AvailabilityStatus.available,
    )

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    restaurant = relationship("Restaurant", back_populates="menu_items")
    schedules = relationship("Schedule", back_populates="menu_item", cascade="all, delete-orphan")
    order_history = relationship("OrderHistory", back_populates="menu_item", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<MenuItem id={self.id} food_name={self.food_name} price={self.price}>"
