"""Implement business logic for customer operations."""

from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.repositories.customer_repository import add_customers
from app.schemas.customer import CustomerCreate


def create_customer(session: Session, customer: CustomerCreate) -> Customer:
    """Create a new customer.

    Convert validated customer data into a Customer model and coordinate
    its persistence through the repository.

    Args:
        session: SQLAlchemy session used for database operations.
        customer: Validated customer data.

    Returns:
        The newly created customer, with database-generated fields populated.
    """

    created_customer = Customer(**customer.model_dump())

    # The customer is wrapped in a list to meet the repository's input requirements.
    created_customer = add_customers(session, [created_customer])[0]

    return created_customer


def create_customers(
    session: Session, customers: list[CustomerCreate]
) -> list[Customer]:
    """Create multiple customers.

    Convert validated customer data into Customer models and coordinate
    their persistence through the repository.

    Args:
        session: SQLAlchemy session used for database operations.
        customers: List of validated customer data.

    Returns:
        The newly created customers, with database-generated fields populated.

    Raises:
        ValueError: If the customer list is empty.
    """

    if not customers:
        raise ValueError("Customer list is empty")

    created_customers = [Customer(**customer.model_dump()) for customer in customers]
    created_customers = add_customers(session, created_customers)

    return created_customers
