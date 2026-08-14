"""
Restaurant management API routes (Restaurant Admin only for write operations).
"""

import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from database.connection import get_db
from models.user import User
from schemas.restaurant import RestaurantCreate, RestaurantUpdate, RestaurantOut
from auth.dependencies import get_current_user, get_current_restaurant_admin
from services import restaurant_service

router = APIRouter(prefix="/restaurants", tags=["Restaurants"])


@router.post("", response_model=RestaurantOut, status_code=status.HTTP_201_CREATED)
def create_restaurant(
    data: RestaurantCreate,
    current_user: User = Depends(get_current_restaurant_admin),
    db: Session = Depends(get_db),
):
    """Create a new restaurant (restaurant_admin only)."""
    return restaurant_service.create_restaurant(db, current_user.id, data)


@router.get("", response_model=list[RestaurantOut])
def list_restaurants(
    mine_only: bool = False,
    active_only: bool = True,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    List restaurants. Customers see all active restaurants.
    Restaurant admins can pass mine_only=true to see only their own.
    """
    owner_id = current_user.id if mine_only else None
    return restaurant_service.list_restaurants(db, owner_id=owner_id, active_only=active_only)


@router.get("/{restaurant_id}", response_model=RestaurantOut)
def get_restaurant(restaurant_id: uuid.UUID, db: Session = Depends(get_db)):
    return restaurant_service.get_restaurant(db, restaurant_id)


@router.put("/{restaurant_id}", response_model=RestaurantOut)
def update_restaurant(
    restaurant_id: uuid.UUID,
    data: RestaurantUpdate,
    current_user: User = Depends(get_current_restaurant_admin),
    db: Session = Depends(get_db),
):
    return restaurant_service.update_restaurant(db, restaurant_id, current_user.id, data)


@router.delete("/{restaurant_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_restaurant(
    restaurant_id: uuid.UUID,
    current_user: User = Depends(get_current_restaurant_admin),
    db: Session = Depends(get_db),
):
    restaurant_service.delete_restaurant(db, restaurant_id, current_user.id)
