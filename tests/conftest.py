"""Provide shared fixtures for testing."""

from decimal import Decimal

import pytest

from app.schemas.customer import CustomerCreate
from app.schemas.order import OrderCreate, OrderProductCreate
from app.schemas.product import ProductCreate

# CUSTOMER


@pytest.fixture
def valid_customer() -> CustomerCreate:
    """Provide a valid customer creation schema."""

    return CustomerCreate(
        first_name="Laura",
        last_name="Martínez",
        email="laura.martinez@example.com",
        phone="+34612345678",
        is_active=True,
    )


@pytest.fixture
def valid_customers() -> list[CustomerCreate]:
    """Provide multiple valid customer creation schemas."""

    return [
        CustomerCreate(
            first_name="Laura",
            last_name="Martínez",
            email="laura.martinez@example.com",
            phone="+34612345678",
            is_active=True,
        ),
        CustomerCreate(
            first_name="Diego",
            last_name="García",
            email="diego.garcia@example.com",
            phone="+34687654321",
            is_active=True,
        ),
        CustomerCreate(
            first_name="Sofía",
            last_name="López",
            email="sofia.lopez@example.com",
            phone=None,
            is_active=False,
        ),
    ]


@pytest.fixture
def customer_mandatory_data() -> dict[str, str]:
    """Provide the mandatory fields for customer creation."""

    return {
        "first_name": "Laura",
        "last_name": "Martínez",
        "email": "laura.martinez@example.com",
    }


# PRODUCT


@pytest.fixture
def valid_product() -> ProductCreate:
    """Provide a valid product creation schema."""

    return ProductCreate(
        name="Python Programming Course",
        product_type="course",
        price=Decimal("49.99"),
        is_active=True,
    )


@pytest.fixture
def valid_products() -> list[ProductCreate]:
    """Provide multiple valid product creation schemas."""

    return [
        ProductCreate(
            name="Python Programming Course",
            product_type="course",
            price=Decimal("49.99"),
            is_active=True,
        ),
        ProductCreate(
            name="Notion Project Planner",
            product_type="template",
            price=Decimal("0.00"),
            is_active=True,
        ),
        ProductCreate(
            name="Book Lovers Club",
            product_type="membership",
            price=Decimal("5.99"),
            is_active=False,
        ),
    ]


@pytest.fixture
def product_mandatory_data() -> dict[str, str | Decimal]:
    """Provide the mandatory fields for product creation."""

    return {
        "name": "Python Programming Course",
        "product_type": "course",
        "price": Decimal("49.99"),
    }


# ORDER


@pytest.fixture
def valid_order() -> OrderCreate:
    """Provide a valid order creation schema."""

    return OrderCreate(
        customer_id=1,
        products=[
            OrderProductCreate(product_id=1, quantity=2),
            OrderProductCreate(product_id=2, quantity=1),
        ],
    )


@pytest.fixture
def valid_orders() -> list[OrderCreate]:
    """Provide multiple valid order creation schemas."""

    return [
        OrderCreate(
            customer_id=1,
            products=[
                OrderProductCreate(product_id=1, quantity=2),
                OrderProductCreate(product_id=2, quantity=1),
            ],
        ),
        OrderCreate(
            customer_id=2,
            products=[
                OrderProductCreate(product_id=1, quantity=1),
            ],
        ),
    ]


@pytest.fixture
def order_product_mandatory_data() -> dict[str, int]:
    """Provide the mandatory fields for order product creation."""

    return {
        "product_id": 1,
        "quantity": 2,
    }


@pytest.fixture
def order_mandatory_data(
    order_product_mandatory_data: dict[str, int],
) -> dict[str, int | list[dict[str, int]]]:
    """Provide the mandatory fields for order creation."""

    return {
        "customer_id": 1,
        "products": [order_product_mandatory_data],
    }
