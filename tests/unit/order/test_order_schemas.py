"""Test order validation schemas."""

from datetime import datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.models.order import Order, OrderStatus
from app.models.order_product import OrderProduct
from app.schemas.order import (OrderCreate, OrderProductCreate,
                               OrderProductResponse, OrderResponse)

# ------------- OrderProductCreate ----------------


def test_order_product_create_with_valid_data(
    order_product_mandatory_data: dict[str, int],
) -> None:
    """Verify OrderProductCreate accepts valid product data."""

    order_product = OrderProductCreate.model_validate(order_product_mandatory_data)

    assert isinstance(order_product, OrderProductCreate)
    assert order_product.product_id == 1
    assert order_product.quantity == 2


@pytest.mark.parametrize(
    "field, value",
    [
        ("product_id", 0),
        ("product_id", -1),
        ("quantity", 0),
        ("quantity", -1),
    ],
    ids=[
        "zero_product_id",
        "negative_product_id",
        "zero_quantity",
        "negative_quantity",
    ],
)
def test_order_product_create_rejects_nonpositive_values(
    field: str, value: int, order_product_mandatory_data: dict[str, int]
) -> None:
    """Verify nonpositive product IDs and quantities are rejected."""

    order_product_mandatory_data[field] = value

    with pytest.raises(ValidationError):
        OrderProductCreate.model_validate(order_product_mandatory_data)


# ------------- OrderProductResponse ----------------


def test_order_product_response_with_valid_data(
    order_product_mandatory_data: dict[str, int],
) -> None:
    """Verify OrderProductResponse accepts valid product data from an ORM object."""

    created_order_product = OrderProduct(
        **order_product_mandatory_data,
        unit_price=Decimal("49.99"),
    )

    order_product_response = OrderProductResponse.model_validate(created_order_product)

    assert isinstance(order_product_response, OrderProductResponse)
    assert order_product_response.product_id == created_order_product.product_id
    assert order_product_response.quantity == created_order_product.quantity
    assert order_product_response.unit_price == created_order_product.unit_price


# ------------- OrderCreate ----------------


def test_order_create_with_valid_data(
    order_mandatory_data: dict[str, int | list[dict[str, int]]],
) -> None:
    """Verify OrderCreate accepts valid order data."""

    order = OrderCreate.model_validate(order_mandatory_data)

    assert isinstance(order, OrderCreate)
    assert order.customer_id == order_mandatory_data["customer_id"]
    assert len(order.products) == len(order_mandatory_data["products"])

    assert (
        order.products[0].product_id
        == order_mandatory_data["products"][0]["product_id"]
    )
    assert order.products[0].quantity == order_mandatory_data["products"][0]["quantity"]


@pytest.mark.parametrize(
    "customer_id",
    [0, -1],
    ids=["zero_customer_id", "negative_customer_id"],
)
def test_order_create_rejects_nonpositive_customer_id(
    customer_id: int, order_mandatory_data: dict[str, int | list[dict[str, int]]]
) -> None:
    """Verify nonpositive customer IDs are rejected."""

    order_mandatory_data["customer_id"] = customer_id

    with pytest.raises(ValidationError):
        OrderCreate.model_validate(order_mandatory_data)


def test_order_create_rejects_empty_products() -> None:
    """Verify an order without products is rejected."""

    with pytest.raises(ValidationError):
        OrderCreate(customer_id=1, products=[])


# ------------- OrderResponse ----------------


def test_order_response_with_valid_data(
    order_product_mandatory_data: dict[str, int],
) -> None:
    """Verify OrderResponse accepts valid order data from an ORM object."""

    created_order_product = OrderProduct(
        **order_product_mandatory_data,
        unit_price=Decimal("49.99"),
    )

    created_order = Order(
        id=1,
        customer_id=1,
        order_products=[created_order_product],
        created_at=datetime.now(),
        total=Decimal("99.98"),
        status=OrderStatus.PENDING,
        paid_at=None,
    )

    order_response = OrderResponse.model_validate(created_order)

    assert isinstance(order_response, OrderResponse)
    assert order_response.id == created_order.id
    assert order_response.customer_id == created_order.customer_id
    assert order_response.created_at == created_order.created_at
    assert order_response.total == created_order.total
    assert order_response.status == created_order.status
    assert order_response.paid_at is None

    assert len(order_response.order_products) == 1

    response_product = order_response.order_products[0]

    assert response_product.product_id == created_order_product.product_id
    assert response_product.quantity == created_order_product.quantity
    assert response_product.unit_price == created_order_product.unit_price


def test_order_response_without_id(
    order_product_mandatory_data: dict[str, int],
) -> None:
    """Verify OrderResponse rejects an order without an ID."""

    created_order_product = OrderProduct(
        **order_product_mandatory_data,
        unit_price=Decimal("49.99"),
    )

    created_order = Order(
        customer_id=1,
        order_products=[created_order_product],
        created_at=datetime.now(),
        total=Decimal("99.98"),
        status=OrderStatus.PENDING,
        paid_at=None,
    )

    with pytest.raises(ValidationError):
        OrderResponse.model_validate(created_order)
