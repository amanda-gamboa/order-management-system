"""Handle order database persistence operations."""

from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.order_product import OrderProduct


def add_orders(session: Session, orders: list[Order]) -> list[Order]:
    """Add orders to the SQLAlchemy session and flush changes to the database.

    Args:
        session: SQLAlchemy session to which the orders are added.
        orders: List of order instances to add.

    Returns:
        The list of orders added to the session.
    """

    session.add_all(orders)
    session.flush()

    return orders
