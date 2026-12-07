"""Define Pydantic schemas for order data validation."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.models.order import OrderStatus

# OrderProduct


class OrderProductCreate(BaseModel):
    """Validate product data submitted when creating an order.

    Ensures that product IDs and quantities are positive integers.
    """

    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class OrderProductResponse(BaseModel):
    """Define product data returned as part of an order response.

    Includes the product ID, quantity, and unit price recorded
    when the order was created.

    The model supports validation from object attributes, allowing
    Pydantic to construct the response directly from SQLAlchemy models.
    """

    product_id: int
    quantity: int
    unit_price: Decimal

    model_config = {"from_attributes": True}


# Order


class OrderCreate(BaseModel):
    """Validate order data submitted when creating an order.

    Requires a positive customer ID and a list of validated order products.
    """

    customer_id: int = Field(gt=0)
    products: list[OrderProductCreate] = Field(min_length=1)


class OrderResponse(BaseModel):
    """Define order data returned to the client.

    Includes database-generated fields, order product details, the calculated
    total, current status, and payment confirmation timestamp.

    The model supports validation from object attributes, allowing
    Pydantic to construct the response directly from SQLAlchemy models.
    """

    id: int
    customer_id: int
    order_products: list[OrderProductResponse]
    created_at: datetime
    total: Decimal
    status: OrderStatus
    paid_at: datetime | None

    model_config = {"from_attributes": True}
