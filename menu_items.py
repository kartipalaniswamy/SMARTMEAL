"""
Menu item management API routes (Restaurant Admin only for write operations).
"""

import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from database.connection import get_db
from models.user import User
from schemas.menu_item import MenuItemCreate, MenuItemUpdate, MenuItemOut
from auth.dependencies import get_current_user, get_current_restaurant_admin
from services import menu_service

router = APIRouter(prefix="/menu-items", tags=["Menu Items"])


@router.post("/restaurants/{restaurant_id}", response_model=MenuItemOut, status_code=status.HTTP_201_CREATED)
def add_menu_item(
    restaurant_id: uuid.UUID,
    data: MenuItemCreate,
    current_user: User = Depends(get_current_restaurant_admin),
    db: Session = Depends(get_db),
):
    """Add a menu item to a restaurant owned by the current admin."""
    return menu_service.create_menu_item(db, restaurant_id, current_user.id, data)


@router.get("", response_model=list[MenuItemOut])
def list_menu_items(
    restaurant_id: uuid.UUID | None = Query(None),
    available_only: bool = Query(False),
    category: str | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return menu_service.list_menu_items(db, restaurant_id, available_only, category)


@router.get("/{menu_item_id}", response_model=MenuItemOut)
def get_menu_item(menu_item_id: uuid.UUID, db: Session = Depends(get_db)):
    return menu_service.get_menu_item(db, menu_item_id)


@router.put("/{menu_item_id}", response_model=MenuItemOut)
def update_menu_item(
    menu_item_id: uuid.UUID,
    data: MenuItemUpdate,
    current_user: User = Depends(get_current_restaurant_admin),
    db: Session = Depends(get_db),
):
    return menu_service.update_menu_item(db, menu_item_id, current_user.id, data)


@router.patch("/{menu_item_id}/toggle-availability", response_model=MenuItemOut)
def toggle_menu_item_availability(
    menu_item_id: uuid.UUID,
    current_user: User = Depends(get_current_restaurant_admin),
    db: Session = Depends(get_db),
):
    return menu_service.toggle_availability(db, menu_item_id, current_user.id)


@router.delete("/{menu_item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_menu_item(
    menu_item_id: uuid.UUID,
    current_user: User = Depends(get_current_restaurant_admin),
    db: Session = Depends(get_db),
):
    menu_service.delete_menu_item(db, menu_item_id, current_user.id)
