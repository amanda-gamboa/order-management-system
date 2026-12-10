"""Test order API integration."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models.order import Order, OrderStatus
from app.models.order_product import OrderProduct
from app.schemas.order import OrderCreate, OrderResponse
from tests.integration.database import TestingSessionLocal

INVALID_ORDER_DATA = [
    ("customer_id", 4, 404),
    ("customer_id", 3, 409),
    ("product_id", 4, 404),
    ("product_id", 3, 409),
    ("product_id", 2, 422),
]

INVALID_DATA_IDS = [
    "nonexisting_customer",
    "inactive_customer",
    "nonexisting_product",
    "inactive_product",
    "duplicate_product",
]


# ------------- Order Creation ----------------


def test_create_order_with_valid_data(
    client: TestClient,
    existing_customer_ids: list[int],
    existing_product_ids: list[int],
    valid_order: OrderCreate,
) -> None:
    """Test order creation with valid data."""

    payload = valid_order.model_dump(mode="json")

    # Ensure payload IDs match existing customer and product IDs
    payload["customer_id"] = existing_customer_ids[0]
    payload["products"][0]["product_id"] = existing_product_ids[0]
    payload["products"][1]["product_id"] = existing_product_ids[1]

    response = client.post("/orders/", json=payload)

    assert response.status_code == 201

    order_response = OrderResponse.model_validate(response.json())

    # Verify response data
    assert order_response.customer_id == payload["customer_id"]
    assert order_response.status == OrderStatus.PENDING
    assert len(order_response.order_products) == len(payload["products"])

    # Product 1 costs 49.99 and has a quantity of 2.
    # Product 2 is free and has a quantity of 1.
    # (49.99 * 2) + (0.00 * 1) = 99.98
    expected_total = Decimal("99.98")
    assert order_response.total == expected_total

    # Verify data persistence
    with TestingSessionLocal() as session:
        db_order = session.get(Order, order_response.id)

        assert db_order is not None
        assert db_order.customer_id == existing_customer_ids[0]
        assert db_order.total == expected_total
        assert db_order.status == OrderStatus.PENDING

        db_order_products = session.scalars(
            select(OrderProduct)
            .where(OrderProduct.order_id == db_order.id)
            .order_by(OrderProduct.product_id)
        ).all()

        expected_order_products_data = [
            (existing_product_ids[0], 2, Decimal("49.99")),
            (existing_product_ids[1], 1, Decimal("0.00")),
        ]

        assert len(db_order_products) == len(expected_order_products_data)

        for db_product, (
            expected_product_id,
            expected_quantity,
            expected_unit_price,
        ) in zip(db_order_products, expected_order_products_data):
            assert db_product.product_id == expected_product_id
            assert db_product.quantity == expected_quantity
            assert db_product.unit_price == expected_unit_price


@pytest.mark.parametrize(
    "field, value, expected_code", INVALID_ORDER_DATA, ids=INVALID_DATA_IDS
)
def test_create_order_rejects_invalid_data(
    client: TestClient,
    valid_order: OrderCreate,
    existing_customer_ids: list[int],
    existing_product_ids: list[int],
    field: str,
    value: int,
    expected_code: int,
) -> None:
    """Verify rejection of invalid order data."""

    if field == "customer_id":
        valid_order.customer_id = value
    else:
        valid_order.products[0].product_id = value

    payload = valid_order.model_dump(mode="json")

    response = client.post("/orders/", json=payload)

    assert response.status_code == expected_code


# ------------- Bulk Order Creation ----------------


def test_create_orders_with_valid_data(
    client: TestClient,
    existing_customer_ids: list[int],
    existing_product_ids: list[int],
    valid_orders: list[OrderCreate],
) -> None:
    """Test bulk order creation with valid data."""

    payload = [order.model_dump(mode="json") for order in valid_orders]

    # Ensure payload IDs match existing customer and product IDs
    payload[0]["customer_id"] = existing_customer_ids[0]
    payload[0]["products"][0]["product_id"] = existing_product_ids[0]
    payload[0]["products"][1]["product_id"] = existing_product_ids[1]

    payload[1]["customer_id"] = existing_customer_ids[1]
    payload[1]["products"][0]["product_id"] = existing_product_ids[0]

    response = client.post("/orders/bulk", json=payload)

    assert response.status_code == 201

    order_responses = [OrderResponse.model_validate(order) for order in response.json()]

    assert len(order_responses) == len(payload)

    # Order 1: (49.99 * 2) + (0.00 * 1) = 99.98
    # Order 2: (49.99 * 1) = 49.99
    expected_totals = [
        Decimal("99.98"),
        Decimal("49.99"),
    ]

    # Verify response data
    for payload_order, order_response, expected_total in zip(
        payload,
        order_responses,
        expected_totals,
    ):
        assert order_response.customer_id == payload_order["customer_id"]
        assert order_response.status == OrderStatus.PENDING
        assert order_response.total == expected_total

    # Verify data persistence
    with TestingSessionLocal() as session:
        db_orders = session.scalars(select(Order).order_by(Order.id)).all()

        assert len(db_orders) == len(payload)

        for db_order, payload_order, expected_total in zip(
            db_orders,
            payload,
            expected_totals,
        ):
            assert db_order.customer_id == payload_order["customer_id"]
            assert db_order.total == expected_total
            assert db_order.status == OrderStatus.PENDING

        db_order_products = session.scalars(
            select(OrderProduct)
            .where(OrderProduct.order_id.in_([order.id for order in db_orders]))
            .order_by(OrderProduct.order_id, OrderProduct.product_id)
        ).all()

        expected_order_products_data = [
            [
                (existing_product_ids[0], 2, Decimal("49.99")),
                (existing_product_ids[1], 1, Decimal("0.00")),
            ],
            [
                (existing_product_ids[0], 1, Decimal("49.99")),
            ],
        ]

        for db_order, expected_product_data in zip(
            db_orders,
            expected_order_products_data,
        ):
            db_products = [
                order_product
                for order_product in db_order_products
                if order_product.order_id == db_order.id
            ]

            assert len(db_products) == len(expected_product_data)

            for db_product, (
                expected_product_id,
                expected_quantity,
                expected_unit_price,
            ) in zip(
                db_products,
                expected_product_data,
            ):
                assert db_product.product_id == expected_product_id
                assert db_product.quantity == expected_quantity
                assert db_product.unit_price == expected_unit_price


@pytest.mark.parametrize(
    "field, value, expected_code", INVALID_ORDER_DATA, ids=INVALID_DATA_IDS
)
def test_create_orders_rejects_invalid_data(
    client: TestClient,
    valid_orders: list[OrderCreate],
    existing_customer_ids: list[int],
    existing_product_ids: list[int],
    field: str,
    value: int,
    expected_code: int,
) -> None:
    """Verify rejection of invalid order data."""

    if field == "customer_id":
        valid_orders[0].customer_id = value
    else:
        valid_orders[0].products[0].product_id = value

    payload = [order.model_dump(mode="json") for order in valid_orders]

    response = client.post("/orders/bulk", json=payload)

    assert response.status_code == expected_code


def test_create_orders_rejects_empty_list(
    client: TestClient,
) -> None:
    """Verify rejection of an empty order list."""

    response = client.post("/orders/bulk", json=[])

    assert response.status_code == 400
