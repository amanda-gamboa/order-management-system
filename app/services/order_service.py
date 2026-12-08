"""Implement business logic for order operations."""

from collections import Counter
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import (CustomerInactiveError, CustomerNotFoundError,
                                 DuplicateOrderProductError,
                                 ProductInactiveError, ProductNotFoundError)
from app.models.order import Order
from app.models.order_product import OrderProduct
from app.repositories.customer_repository import get_customers_by_id
from app.repositories.order_repository import add_orders
from app.repositories.product_repository import get_products_by_id
from app.schemas.order import OrderCreate


def create_order(session: Session, order: OrderCreate) -> Order:
    """Create a new order.

    Validate customer and product data, calculate the order total using
    product prices retrieved from the database, and coordinate the
    persistence of the order and its associated products through the repository.

    Args:
        session: SQLAlchemy session used for database operations.
        order: Validated order data.

    Returns:
        The newly created order, with database-generated fields populated.

    Raises:
        CustomerNotFoundError: If the customer does not exist.
        CustomerInactiveError: If the customer is inactive.
        DuplicateOrderProductError: If a product appears more than once.
        ProductNotFoundError: If one or more products do not exist.
        ProductInactiveError: If one or more products are inactive.
    """

    customer_id = order.customer_id
    products = order.products

    product_ids = [product.product_id for product in products]

    # Validate duplicate products in memory first to fail fast before querying the database.
    if len(set(product_ids)) != len(product_ids):
        duplicate_products = [
            product_id
            for product_id, count in Counter(product_ids).items()
            if count > 1
        ]
        raise DuplicateOrderProductError(
            f"Duplicate products: {duplicate_products}. A product cannot appear twice in an order. Increase the quantity instead."
        )

    # Customer validation
    # The customer's id is wrapped in a list to meet the repository's input requirements.
    db_customer_list = get_customers_by_id(session, [customer_id])
    if not db_customer_list:
        raise CustomerNotFoundError("The customer does not exist.")

    db_customer = db_customer_list[0]
    if not db_customer.is_active:
        raise CustomerInactiveError("The customer is not active.")

    # Product validation
    db_products = get_products_by_id(session, product_ids)
    if len(db_products) != len(product_ids):
        if not db_products:
            raise ProductNotFoundError("None of the products exist.")

        db_product_ids = {db_product.id for db_product in db_products}
        missing_products = sorted(set(product_ids) - db_product_ids)
        raise ProductNotFoundError(f"Missing products: {missing_products}")

    inactive_products = sorted(
        db_product.id for db_product in db_products if not db_product.is_active
    )

    if inactive_products:
        raise ProductInactiveError(f"Inactive products: {inactive_products}")

    # Order price total calculation
    db_products_by_id = {db_product.id: db_product for db_product in db_products}

    total = Decimal("0.00")
    for product in products:
        quantity = product.quantity
        price = db_products_by_id[product.product_id].price
        total += quantity * price

    # Order data persistence
    order_products = [
        OrderProduct(
            product_id=product.product_id,
            quantity=product.quantity,
            unit_price=db_products_by_id[product.product_id].price,
        )
        for product in products
    ]

    created_order = Order(
        customer_id=customer_id, total=total, order_products=order_products
    )

    # The created order is wrapped in a list to meet the repository's input requirements.
    created_order = add_orders(session, [created_order])[0]

    return created_order


def create_orders(session: Session, orders: list[OrderCreate]) -> list[Order]:
    """Create multiple orders.

    Validate shared customer and product data, calculate each order total
    using product prices retrieved from the database, and coordinate
    the persistence of all orders and their associated products through
    the repository.

    Args:
        session: SQLAlchemy session used for database operations.
        orders: List of validated order data.

    Returns:
        The newly created orders, with database-generated fields populated.

    Raises:
        ValueError: If the order list is empty.
        CustomerNotFoundError: If one or more customers do not exist.
        CustomerInactiveError: If one or more customers are inactive.
        DuplicateOrderProductError: If a product appears more than once
            within any order.
        ProductNotFoundError: If one or more products do not exist.
        ProductInactiveError: If one or more products are inactive.
    """

    if not orders:
        raise ValueError("Order list is empty.")

    # Validate duplicate products in memory first to fail fast before querying the database.
    duplicate_products_by_order = []
    for i, order in enumerate(orders):
        products = order.products
        product_ids = [product.product_id for product in products]

        if len(set(product_ids)) != len(product_ids):
            duplicate_products = [
                product_id
                for product_id, count in Counter(product_ids).items()
                if count > 1
            ]
            duplicate_products_by_order.append({f"order #{i+1}": duplicate_products})

    if duplicate_products_by_order:
        raise DuplicateOrderProductError(
            f"Duplicate products: {duplicate_products_by_order}. A product cannot appear twice in an order. Increase the quantity instead."
        )

    # Customer validation
    unique_customer_ids = list({order.customer_id for order in orders})

    db_customers = get_customers_by_id(session, unique_customer_ids)

    if len(db_customers) != len(unique_customer_ids):
        if not db_customers:
            raise CustomerNotFoundError("None of the customers exist.")

        db_customer_ids = {db_customer.id for db_customer in db_customers}
        missing_customer_ids = set(unique_customer_ids) - db_customer_ids

        missing_customers_with_orders = []
        for missing_customer_id in missing_customer_ids:
            missing_customer_orders = [
                f"order #{i+1}"
                for i, order in enumerate(orders)
                if order.customer_id == missing_customer_id
            ]
            missing_customers_with_orders.append(
                {missing_customer_id: missing_customer_orders}
            )

        raise CustomerNotFoundError(
            f"Missing customers: {missing_customers_with_orders}"
        )

    inactive_customer_ids = {
        db_customer.id for db_customer in db_customers if not db_customer.is_active
    }

    if inactive_customer_ids:
        inactive_customers_with_orders = []
        for inactive_customer_id in inactive_customer_ids:
            inactive_customer_orders = [
                f"order #{i+1}"
                for i, order in enumerate(orders)
                if order.customer_id == inactive_customer_id
            ]

            inactive_customers_with_orders.append(
                {inactive_customer_id: inactive_customer_orders}
            )
        raise CustomerInactiveError(
            f"Inactive customers: {inactive_customers_with_orders}"
        )

    # Product validation
    unique_product_ids = list(
        {product.product_id for order in orders for product in order.products}
    )

    db_products = get_products_by_id(session, unique_product_ids)

    if len(db_products) != len(unique_product_ids):
        if not db_products:
            raise ProductNotFoundError("None of the products exist.")

        db_product_ids = {db_product.id for db_product in db_products}
        missing_product_ids = set(unique_product_ids) - db_product_ids

        missing_products_by_order = []
        for i, order in enumerate(orders):
            product_ids = {product.product_id for product in order.products}
            missing_products = sorted(product_ids & missing_product_ids)

            if missing_products:
                missing_products_by_order.append({f"order #{i+1}": missing_products})
        raise ProductNotFoundError(f"Missing products: {missing_products_by_order}")

    inactive_product_ids = {
        product.id for product in db_products if not product.is_active
    }

    if inactive_product_ids:
        inactive_products_by_order = []
        for i, order in enumerate(orders):
            product_ids = {product.product_id for product in order.products}
            inactive_products = sorted(product_ids & inactive_product_ids)

            if inactive_products:
                inactive_products_by_order.append({f"order #{i+1}": inactive_products})
        raise ProductInactiveError(f"Inactive products: {inactive_products_by_order}")

    db_products_by_id = {db_product.id: db_product for db_product in db_products}

    created_orders = []
    for order in orders:
        # Order price total calculation
        total = Decimal("0.00")
        for product in order.products:
            quantity = product.quantity
            price = db_products_by_id[product.product_id].price
            total += quantity * price

        # Data persistence
        order_products = [
            OrderProduct(
                product_id=product.product_id,
                quantity=product.quantity,
                unit_price=db_products_by_id[product.product_id].price,
            )
            for product in order.products
        ]

        created_order = Order(
            customer_id=order.customer_id, total=total, order_products=order_products
        )
        created_orders.append(created_order)

    created_orders = add_orders(session, created_orders)

    return created_orders
