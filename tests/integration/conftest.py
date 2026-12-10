"""Provide fixtures for integration tests."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.dependencies import get_session
from app.main import app
from app.models.base import Base
from app.models.customer import Customer
from app.models.product import Product
from app.schemas.customer import CustomerCreate
from app.schemas.product import ProductCreate
from tests.integration.database import TestingSessionLocal, test_engine


def get_test_session() -> Generator[Session, None, None]:
    """Provide a database session for integration tests."""

    with TestingSessionLocal.begin() as session:
        yield session


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """Provide a TestClient connected to the testing database."""

    previous_override = app.dependency_overrides.get(get_session)

    app.dependency_overrides[get_session] = get_test_session

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_session, None)
        else:
            app.dependency_overrides[get_session] = previous_override


@pytest.fixture(autouse=True)
def reset_database() -> Generator[None, None, None]:
    """Automatically reset the database before and after each integration test."""

    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def existing_customer_ids(
    valid_customers: list[CustomerCreate],
) -> list[int]:
    """Insert customers into the testing database and return their IDs."""

    customers = [Customer(**customer.model_dump()) for customer in valid_customers]

    with TestingSessionLocal.begin() as session:
        session.add_all(customers)
        session.flush()

        customer_ids = [customer.id for customer in customers]

    return customer_ids


@pytest.fixture
def existing_product_ids(
    valid_products: list[ProductCreate],
) -> list[int]:
    """Insert products into the testing database and return their IDs."""

    products = [Product(**product.model_dump()) for product in valid_products]

    with TestingSessionLocal.begin() as session:
        session.add_all(products)
        session.flush()

        product_ids = [product.id for product in products]

    return product_ids
