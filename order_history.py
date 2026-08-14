"""
Order history API routes (Customer only).
"""

from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session

from database.connection import get_db
from models.user import User
from schemas.order_history import OrderHistoryCreate, OrderHistoryOut, OrderHistoryDetailOut
from auth.dependencies import get_current_customer
from services import order_history_service

router = APIRouter(prefix="/order-history", tags=["Order History"])


@router.post("", response_model=OrderHistoryOut, status_code=status.HTTP_201_CREATED)
def add_order_history(
    data: OrderHistoryCreate,
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """Record a past order (used as input for AI analysis and budget tracking)."""
    return order_history_service.create_order_history(db, current_user.id, data)


@router.get("", response_model=list[OrderHistoryDetailOut])
def list_order_history(
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    return order_history_service.list_order_history(db, current_user.id, limit)
