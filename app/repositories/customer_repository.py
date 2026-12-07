"""Handle customer database persistence operations."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.customer import Customer


def add_customers(session: Session, customers: list[Customer]) -> list[Customer]:
    """Add customers to the SQLAlchemy session and flush changes to the database.

    Args:
        session: SQLAlchemy session to which the customers are added.
        customers: List of customer instances to add.

    Returns:
        The list of customers added to the session.
    """

    session.add_all(customers)
    session.flush()

    return customers


def get_customers_by_id(session: Session, customer_ids: list[int]) -> list[Customer]:
    """Retrieve customers from the database matching the provided IDs.

    Args:
        session: SQLAlchemy session used to execute the query.
        customer_ids: List of customer IDs to search for.

    Returns:
        A list of matching Customer instances.
    """

    stmt = select(Customer).where(Customer.id.in_(customer_ids))
    return list(session.scalars(stmt).all())
