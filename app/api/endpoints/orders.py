"""Define API endpoints for order operations."""

from fastapi import APIRouter, HTTPException, status

from app.api.dependencies import SessionDep
from app.schemas.order import OrderCreate, OrderResponse
from app.services.order_service import create_order, create_orders

router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=OrderResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "Customer or product not found",
        },
        status.HTTP_409_CONFLICT: {
            "description": "Customer or product inactive",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Duplicate products in the order",
        },
    },
)
def create_order_endpoint(session: SessionDep, order: OrderCreate) -> OrderResponse:
    """Create a new order.

    Args:
        session: SQLAlchemy session used to persist the order in the database.
        order: Validated order data provided in the request body.

    Returns:
        The newly created order, including its ID and associated products.

    Raises:
        HTTPException: 404 if the customer or one or more products do not exist.
        HTTPException: 409 if the customer or one or more products are inactive.
        HTTPException: 422 if a product appears more than once in the order.
    """

    return create_order(session, order)


@router.post(
    "/bulk",
    status_code=status.HTTP_201_CREATED,
    response_model=list[OrderResponse],
    responses={
        status.HTTP_400_BAD_REQUEST: {
            "description": "Order list cannot be empty",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": "One or more customers or products not found",
        },
        status.HTTP_409_CONFLICT: {
            "description": "One or more customers or products inactive",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Duplicate products within one or more orders",
        },
    },
)
def create_orders_endpoint(
    session: SessionDep, orders: list[OrderCreate]
) -> list[OrderResponse]:
    """Create multiple orders in a single request.

    Args:
        session: SQLAlchemy session used to persist the orders in the database.
        orders: List of validated order data provided in the request body.

    Returns:
        The newly created orders, including their IDs and associated products.

    Raises:
        HTTPException: 400 if the order list is empty.
        HTTPException: 404 if one or more customers or products do not exist.
        HTTPException: 409 if one or more customers or products are inactive.
        HTTPException: 422 if a product appears more than once within any order.
    """

    try:
        return create_orders(session, orders)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
