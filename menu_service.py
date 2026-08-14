"""
Service layer for MenuItem CRUD operations.
"""

import uuid
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from models.menu_item import MenuItem
from models.restaurant import Restaurant
from schemas.menu_item import MenuItemCreate, MenuItemUpdate


def _get_owned_restaurant(db: Session, restaurant_id: uuid.UUID, owner_id: uuid.UUID) -> Restaurant:
    restaurant = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")
    if restaurant.owner_id != owner_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this restaurant")
    return restaurant


def create_menu_item(
    db: Session, restaurant_id: uuid.UUID, owner_id: uuid.UUID, data: MenuItemCreate
) -> MenuItem:
    _get_owned_restaurant(db, restaurant_id, owner_id)

    menu_item = MenuItem(
        restaurant_id=restaurant_id,
        food_name=data.food_name,
        price=data.price,
        category=data.category,
        availability=data.availability,
    )
    db.add(menu_item)
    db.commit()
    db.refresh(menu_item)
    return menu_item


def get_menu_item(db: Session, menu_item_id: uuid.UUID) -> MenuItem:
    menu_item = db.query(MenuItem).filter(MenuItem.id == menu_item_id).first()
    if not menu_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    return menu_item


def list_menu_items(
    db: Session,
    restaurant_id: uuid.UUID | None = None,
    available_only: bool = False,
    category: str | None = None,
) -> list[MenuItem]:
    query = db.query(MenuItem)
    if restaurant_id is not None:
        query = query.filter(MenuItem.restaurant_id == restaurant_id)
    if available_only:
        query = query.filter(MenuItem.availability == "available")
    if category:
        query = query.filter(MenuItem.category == category)
    return query.order_by(MenuItem.food_name.asc()).all()


def update_menu_item(
    db: Session, menu_item_id: uuid.UUID, owner_id: uuid.UUID, data: MenuItemUpdate
) -> MenuItem:
    menu_item = get_menu_item(db, menu_item_id)
    _get_owned_restaurant(db, menu_item.restaurant_id, owner_id)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(menu_item, field, value)

    db.commit()
    db.refresh(menu_item)
    return menu_item


def delete_menu_item(db: Session, menu_item_id: uuid.UUID, owner_id: uuid.UUID) -> None:
    menu_item = get_menu_item(db, menu_item_id)
    _get_owned_restaurant(db, menu_item.restaurant_id, owner_id)

    db.delete(menu_item)
    db.commit()


def toggle_availability(db: Session, menu_item_id: uuid.UUID, owner_id: uuid.UUID) -> MenuItem:
    from models.menu_item import AvailabilityStatus

    menu_item = get_menu_item(db, menu_item_id)
    _get_owned_restaurant(db, menu_item.restaurant_id, owner_id)

    menu_item.availability = (
        AvailabilityStatus.unavailable
        if menu_item.availability == AvailabilityStatus.available
        else AvailabilityStatus.available
    )
    db.commit()
    db.refresh(menu_item)
    return menu_item
