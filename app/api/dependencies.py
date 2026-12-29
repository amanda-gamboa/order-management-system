"""Provide shared dependencies for API endpoints."""

from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET
from app.core.database import SessionLocal
from app.payments.gateway import PaymentGateway
from app.payments.stripe_gateway import StripeGateway


def get_session() -> Generator[Session, None, None]:
    """Provide a SQLAlchemy session with transaction management.

    Yields:
        A SQLAlchemy session for database operations.

    The transaction is committed if the operations succeed
    or rolled back if an exception occurs.
    """

    with SessionLocal.begin() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def get_stripe_payment_gateway() -> PaymentGateway:
    """Provide a Stripe payment gateway."""

    return StripeGateway()


StripePaymentGatewayDep = Annotated[
    PaymentGateway,
    Depends(get_stripe_payment_gateway),
]


async def get_stripe_webhook_payload(request: Request) -> bytes:
    """Provide the raw Stripe webhook payload."""

    return await request.body()


StripeWebhookPayloadDep = Annotated[bytes, Depends(get_stripe_webhook_payload)]


def verify_stripe_credentials() -> None:
    """Verify that all required Stripe credentials are configured."""

    if not STRIPE_SECRET_KEY or not STRIPE_WEBHOOK_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Stripe payment integration credentials are not configured.",
        )
