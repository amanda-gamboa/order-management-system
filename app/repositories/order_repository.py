"""Handle order database persistence operations."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.order import Order, OrderStatus


def add_orders(session: Session, orders: list[Order]) -> None:
    """Add orders to the SQLAlchemy session and flush changes to the database.

    Args:
        session: SQLAlchemy session to which the orders are added.
        orders: List of order instances to add.
    """

    session.add_all(orders)
    session.flush()


def get_orders_by_id(
    session: Session,
    order_ids: list[int],
    *,
    for_update: bool = False,
) -> list[Order]:
    """Retrieve orders from the database matching the provided IDs.

    Args:
        session: SQLAlchemy session used to execute the query.
        order_ids: List of order IDs to search for.
        for_update: If True, locks the selected database rows (`SELECT ... FOR UPDATE`)
            until the current transaction finishes to prevent race conditions.
            Must be passed as a keyword argument. Defaults to False.

    Returns:
        A list of matching Order instances.
    """

    if not order_ids:
        return []

    stmt = select(Order).where(Order.id.in_(order_ids))

    if for_update:
        stmt = stmt.with_for_update()

    return list(session.scalars(stmt).all())


def mark_order_paid(session: Session, order_id: int) -> bool:
    """Mark a pending order as paid.

    Only transitions orders currently in PENDING status to ensure idempotency
    and prevent overwriting already completed or cancelled orders.

    Args:
        session: SQLAlchemy session used to execute the update.
        order_id: Primary key of the order to update.

    Returns:
        True if the order was pending and successfully updated, False otherwise.
    """

    stmt = (
        update(Order)
        .where(
            Order.id == order_id,
            Order.status == OrderStatus.PENDING,
        )
        .values(status=OrderStatus.PAID)
    )

    result = session.execute(stmt)
    return result.rowcount == 1
