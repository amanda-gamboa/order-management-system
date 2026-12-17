"""Handle order database persistence operations."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.order import Order


def add_orders(session: Session, orders: list[Order]) -> None:
    """Add orders to the SQLAlchemy session and flush changes to the database.

    Args:
        session: SQLAlchemy session to which the orders are added.
        orders: List of order instances to add.
    """

    session.add_all(orders)
    session.flush()
