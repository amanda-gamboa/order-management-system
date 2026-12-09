"""Test order service operations."""

import re
from decimal import Decimal
from unittest.mock import Mock

import pytest

from app.core.exceptions import (CustomerInactiveError, CustomerNotFoundError,
                                 DuplicateOrderProductError,
                                 ProductInactiveError, ProductNotFoundError)
from app.models.order import Order
from app.models.order_product import OrderProduct
from app.schemas.order import OrderCreate
from app.services.order_service import create_order, create_orders

# ------------- create_order() ----------------


def test_create_order_with_valid_schema(
    session: Mock,
    mock_get_customers_by_id: Mock,
    mock_get_products_by_id: Mock,
    mock_add_orders: Mock,
    valid_order: OrderCreate,
) -> None:
    """Verify successful order creation with valid input data."""

    created_order = create_order(session, valid_order)

    # Verify customer retrieval
    mock_get_customers_by_id.assert_called_once()

    # The customer ID is wrapped in a list to meet the repository's input requirements.
    passed_session, passed_customer_id_list = mock_get_customers_by_id.call_args.args

    assert passed_session is session
    assert passed_customer_id_list == [valid_order.customer_id]

    # Verify product retrieval
    mock_get_products_by_id.assert_called_once()

    passed_session, passed_product_ids = mock_get_products_by_id.call_args.args

    assert passed_session is session
    assert set(passed_product_ids) == {
        product.product_id for product in valid_order.products
    }

    # Verify order persistence
    mock_add_orders.assert_called_once()

    # The order is wrapped in a list to meet the repository's input requirements.
    passed_session, passed_order_list = mock_add_orders.call_args.args

    assert passed_session is session
    assert isinstance(passed_order_list, list)
    assert len(passed_order_list) == 1

    passed_order = passed_order_list[0]

    assert isinstance(passed_order, Order)
    assert created_order is passed_order

    # Verify order data
    assert created_order.customer_id == valid_order.customer_id

    # Product 1 costs 49.99 and has a quantity of 2.
    # Product 2 is free and has a quantity of 1.
    # (49.99 * 2) + (0.00 * 1) = 99.98
    expected_total = Decimal("99.98")
    assert created_order.total == expected_total

    # Verify order products
    assert len(created_order.order_products) == len(valid_order.products)

    created_products_by_id = {
        product.product_id: product for product in created_order.order_products
    }

    for requested_product in valid_order.products:
        created_product = created_products_by_id[requested_product.product_id]

        assert created_product.quantity == requested_product.quantity

    # Verify unit prices are properly taken from the mock database products
    assert created_products_by_id[1].unit_price == Decimal("49.99")
    assert created_products_by_id[2].unit_price == Decimal("0.00")


def test_create_order_rejects_nonexistent_customer(
    session: Mock,
    mock_get_customers_by_id: Mock,
    valid_order: OrderCreate,
) -> None:
    """Verify an error is raised when the customer does not exist."""

    valid_order.customer_id = 4
    with pytest.raises(CustomerNotFoundError, match="The customer does not exist."):
        create_order(session, valid_order)


def test_create_order_rejects_inactive_customer(
    session: Mock,
    mock_get_customers_by_id: Mock,
    valid_order: OrderCreate,
) -> None:
    """Verify an error is raised when the customer is inactive."""

    # The third customer is inactive
    valid_order.customer_id = 3
    with pytest.raises(CustomerInactiveError, match="The customer is not active."):
        create_order(session, valid_order)


def test_create_order_rejects_nonexistent_product(
    session: Mock,
    mock_get_customers_by_id: Mock,
    mock_get_products_by_id: Mock,
    valid_order: OrderCreate,
) -> None:
    """Verify an error is raised when a product does not exist."""

    valid_order.products[0].product_id = 4
    expected_message = "Missing products: [4]"

    with pytest.raises(ProductNotFoundError, match=re.escape(expected_message)):
        create_order(session, valid_order)


def test_create_order_rejects_inactive_product(
    session: Mock,
    mock_get_customers_by_id: Mock,
    mock_get_products_by_id: Mock,
    mock_add_orders: Mock,
    valid_order: OrderCreate,
) -> None:
    """Verify an error is raised when a product is inactive."""

    # The third product is inactive
    valid_order.products[0].product_id = 3
    expected_message = "Inactive products: [3]"

    with pytest.raises(ProductInactiveError, match=re.escape(expected_message)):
        create_order(session, valid_order)


def test_create_order_rejects_duplicate_products(
    session: Mock,
    valid_order: OrderCreate,
) -> None:
    """Verify an error is raised when the order contains duplicate products."""

    first_product_id = valid_order.products[0].product_id
    valid_order.products[1].product_id = first_product_id
    expected_message = "Duplicate products: [1]. A product cannot appear twice in an order. Increase the quantity instead."

    with pytest.raises(DuplicateOrderProductError, match=re.escape(expected_message)):
        create_order(session, valid_order)


# ------------- create_orders() ----------------


def test_create_orders_with_valid_schema(
    session: Mock,
    mock_get_customers_by_id: Mock,
    mock_get_products_by_id: Mock,
    mock_add_orders: Mock,
    valid_orders: list[OrderCreate],
) -> None:
    """Verify successful order creation with valid input data."""

    created_orders = create_orders(session, valid_orders)

    # Verify customer retrieval
    mock_get_customers_by_id.assert_called_once()

    passed_session, passed_customer_ids = mock_get_customers_by_id.call_args.args

    assert passed_session is session

    valid_customer_ids = {valid_order.customer_id for valid_order in valid_orders}

    assert set(passed_customer_ids) == valid_customer_ids

    # Verify product retrieval
    mock_get_products_by_id.assert_called_once()

    passed_session, passed_product_ids = mock_get_products_by_id.call_args.args

    valid_product_ids = {
        product.product_id
        for valid_order in valid_orders
        for product in valid_order.products
    }

    assert passed_session is session
    assert set(passed_product_ids) == valid_product_ids

    # Verify order persistence
    mock_add_orders.assert_called_once()

    passed_session, passed_orders = mock_add_orders.call_args.args

    assert passed_session is session
    assert isinstance(passed_orders, list)
    assert len(passed_orders) == len(valid_orders)
    assert len(created_orders) == len(valid_orders)

    # Verify order data
    # Order 1: (49.99 * 2) + (0.00 * 1) = 99.98
    # Order 2: (49.99 * 1) = 49.99
    expected_totals = [
        Decimal("99.98"),
        Decimal("49.99"),
    ]

    for i, valid_order in enumerate(valid_orders):
        created_order = created_orders[i]
        passed_order = passed_orders[i]

        assert isinstance(passed_order, Order)
        assert created_order is passed_order

        assert created_order.customer_id == valid_order.customer_id
        assert created_order.total == expected_totals[i]

        # Verify order products
        assert len(created_order.order_products) == len(valid_order.products)

        created_products_by_id = {
            product.product_id: product for product in created_order.order_products
        }

        for requested_product in valid_order.products:
            created_product = created_products_by_id[requested_product.product_id]

            assert created_product.quantity == requested_product.quantity

        # Verify unit prices are properly taken from the mock database products
        assert created_products_by_id[1].unit_price == Decimal("49.99")

        if 2 in created_products_by_id:
            assert created_products_by_id[2].unit_price == Decimal("0.00")


def test_create_orders_rejects_nonexistent_customer(
    session: Mock,
    mock_get_customers_by_id: Mock,
    valid_orders: list[OrderCreate],
) -> None:
    """Verify an error is raised when the customer does not exist."""

    valid_orders[0].customer_id = 4
    expected_message = "Missing customers: [{4: ['order #1']}]"

    with pytest.raises(CustomerNotFoundError, match=re.escape(expected_message)):
        create_orders(session, valid_orders)


def test_create_orders_rejects_inactive_customer(
    session: Mock,
    mock_get_customers_by_id: Mock,
    valid_orders: list[OrderCreate],
) -> None:
    """Verify an error is raised when the customer is inactive."""

    # The third customer is inactive
    valid_orders[0].customer_id = 3
    expected_message = "Inactive customers: [{3: ['order #1']}]"

    with pytest.raises(CustomerInactiveError, match=re.escape(expected_message)):
        create_orders(session, valid_orders)


def test_create_orders_rejects_nonexistent_product(
    session: Mock,
    mock_get_customers_by_id: Mock,
    mock_get_products_by_id: Mock,
    valid_orders: list[OrderCreate],
) -> None:
    """Verify an error is raised when a product does not exist."""

    valid_orders[0].products[0].product_id = 4
    expected_message = "Missing products: [{'order #1': [4]}]"

    with pytest.raises(ProductNotFoundError, match=re.escape(expected_message)):
        create_orders(session, valid_orders)


def test_create_orders_rejects_inactive_product(
    session: Mock,
    mock_get_customers_by_id: Mock,
    mock_get_products_by_id: Mock,
    mock_add_orders: Mock,
    valid_orders: list[OrderCreate],
) -> None:
    """Verify an error is raised when a product is inactive."""

    # The third product is inactive
    valid_orders[0].products[0].product_id = 3
    expected_message = "Inactive products: [{'order #1': [3]}]"

    with pytest.raises(ProductInactiveError, match=re.escape(expected_message)):
        create_orders(session, valid_orders)


def test_create_orders_rejects_duplicate_products(
    session: Mock,
    valid_orders: list[OrderCreate],
) -> None:
    """Verify an error is raised when the order contains duplicate products."""

    first_product_id = valid_orders[0].products[0].product_id
    valid_orders[0].products[1].product_id = first_product_id
    expected_message = "Duplicate products: [{'order #1': [1]}]. A product cannot appear twice in an order. Increase the quantity instead."

    with pytest.raises(DuplicateOrderProductError, match=re.escape(expected_message)):
        create_orders(session, valid_orders)


def test_create_orders_rejects_empty_order_list(session: Mock) -> None:
    """Verify an error is raised when the order list is empty."""

    with pytest.raises(ValueError, match="Order list is empty"):
        create_orders(session, [])
