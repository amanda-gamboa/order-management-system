"""Provide fixtures for unit tests."""

from collections.abc import Generator
from unittest.mock import Mock, patch

import pytest
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.product import Product
from app.schemas.customer import CustomerCreate
from app.schemas.product import ProductCreate


@pytest.fixture
def session() -> Mock:
    """Provide a mock database session."""

    return Mock(spec=Session)


# CUSTOMER


@pytest.fixture
def mock_add_customers() -> Generator[Mock, None, None]:
    """Mock the customer repository persistence function for unit testing."""

    with patch(
        "app.services.customer_service.add_customers",
        side_effect=lambda session, customers: customers,
    ) as mock_add_customers:
        yield mock_add_customers


@pytest.fixture
def mock_get_customers_by_id(
    valid_customers: list[CustomerCreate],
) -> Generator[Mock, None, None]:
    """Mock the customer repository ID-based retrieval function for unit testing."""

    mock_db_customers = [
        Customer(**valid_customer.model_dump(), id=i + 1)
        for i, valid_customer in enumerate(valid_customers)
    ]

    with patch(
        "app.services.order_service.get_customers_by_id",
        side_effect=lambda session, customer_ids: [
            customer for customer in mock_db_customers if customer.id in customer_ids
        ],
    ) as mock_get_customers_by_id:
        yield mock_get_customers_by_id


# PRODUCT


@pytest.fixture
def mock_add_products() -> Generator[Mock, None, None]:
    """Mock the product repository persistence function for unit testing."""

    with patch(
        "app.services.product_service.add_products",
        side_effect=lambda session, products: products,
    ) as mock_add_products:
        yield mock_add_products


@pytest.fixture
def mock_get_products_by_id(
    valid_products: list[ProductCreate],
) -> Generator[Mock, None, None]:
    """Mock the product repository ID-based retrieval function for unit testing."""

    mock_db_products = [
        Product(**valid_product.model_dump(), id=i + 1)
        for i, valid_product in enumerate(valid_products)
    ]

    with patch(
        "app.services.order_service.get_products_by_id",
        side_effect=lambda session, product_ids: [
            product for product in mock_db_products if product.id in product_ids
        ],
    ) as mock_get_products_by_id:
        yield mock_get_products_by_id


# ORDER


@pytest.fixture
def mock_add_orders() -> Generator[Mock, None, None]:
    """Mock the order repository persistence function for unit testing."""

    with patch(
        "app.services.order_service.add_orders",
        side_effect=lambda session, orders: orders,
    ) as mock_add_orders:
        yield mock_add_orders
