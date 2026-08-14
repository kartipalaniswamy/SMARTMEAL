"""
Service layer for OrderHistory records.
"""

import uuid
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from models.order_history import OrderHistory
from models.menu_item import MenuItem
from schemas.order_history import OrderHistoryCreate, OrderHistoryDetailOut


def create_order_history(db: Session, user_id: uuid.UUID, data: OrderHistoryCreate) -> OrderHistory:
    menu_item = db.query(MenuItem).filter(MenuItem.id == data.menu_item_id).first()
    if not menu_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")

    order = OrderHistory(
        user_id=user_id,
        menu_item_id=data.menu_item_id,
        date=data.date,
        amount=data.amount,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def list_order_history(db: Session, user_id: uuid.UUID, limit: int = 100) -> list[OrderHistoryDetailOut]:
    from models.restaurant import Restaurant

    rows = (
        db.query(OrderHistory, MenuItem, Restaurant)
        .join(MenuItem, OrderHistory.menu_item_id == MenuItem.id)
        .join(Restaurant, MenuItem.restaurant_id == Restaurant.id)
        .filter(OrderHistory.user_id == user_id)
        .order_by(OrderHistory.date.desc())
        .limit(limit)
        .all()
    )

    return [
        OrderHistoryDetailOut(
            id=order.id,
            user_id=order.user_id,
            menu_item_id=order.menu_item_id,
            date=order.date,
            amount=order.amount,
            created_at=order.created_at,
            food_name=menu_item.food_name,
            restaurant_name=restaurant.name,
        )
        for order, menu_item, restaurant in rows
    ]
