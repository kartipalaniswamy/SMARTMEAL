"""
Service layer for Restaurant CRUD operations.
"""

import uuid
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from models.restaurant import Restaurant
from schemas.restaurant import RestaurantCreate, RestaurantUpdate


def create_restaurant(db: Session, owner_id: uuid.UUID, data: RestaurantCreate) -> Restaurant:
    restaurant = Restaurant(
        name=data.name,
        owner_id=owner_id,
        description=data.description,
        address=data.address,
    )
    db.add(restaurant)
    db.commit()
    db.refresh(restaurant)
    return restaurant


def get_restaurant(db: Session, restaurant_id: uuid.UUID) -> Restaurant:
    restaurant = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")
    return restaurant


def list_restaurants(db: Session, owner_id: uuid.UUID | None = None, active_only: bool = False) -> list[Restaurant]:
    query = db.query(Restaurant)
    if owner_id is not None:
        query = query.filter(Restaurant.owner_id == owner_id)
    if active_only:
        query = query.filter(Restaurant.is_active.is_(True))
    return query.order_by(Restaurant.created_at.desc()).all()


def update_restaurant(
    db: Session, restaurant_id: uuid.UUID, owner_id: uuid.UUID, data: RestaurantUpdate
) -> Restaurant:
    restaurant = get_restaurant(db, restaurant_id)
    if restaurant.owner_id != owner_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this restaurant")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(restaurant, field, value)

    db.commit()
    db.refresh(restaurant)
    return restaurant


def delete_restaurant(db: Session, restaurant_id: uuid.UUID, owner_id: uuid.UUID) -> None:
    restaurant = get_restaurant(db, restaurant_id)
    if restaurant.owner_id != owner_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this restaurant")

    db.delete(restaurant)
    db.commit()
