"""Define API endpoints for payment operations."""

import stripe
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.dependencies import (SessionDep, StripePaymentGatewayDep,
                                  StripeWebhookPayloadDep,
                                  verify_stripe_credentials)
from app.core.config import (PAYMENT_CURRENCY, PAYMENT_RETURN_URL,
                             STRIPE_WEBHOOK_SECRET)
from app.schemas.payment import PaymentCreate, PaymentResponse
from app.services.payment_service import (complete_stripe_checkout_payment,
                                          create_payment,
                                          expire_stripe_checkout_payment)

router = APIRouter(
    prefix="/payments",
    tags=["Payments"],
    dependencies=[Depends(verify_stripe_credentials)],
)


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=PaymentResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "Order not found",
        },
        status.HTTP_409_CONFLICT: {
            "description": "Order cannot be paid",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Order total must be greater than zero",
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "description": "Stripe payment integration is not configured",
        },
    },
)
def create_payment_endpoint(
    session: SessionDep,
    payment_gateway: StripePaymentGatewayDep,
    payment_data: PaymentCreate,
) -> PaymentResponse:
    """Create a payment and return the provider checkout URL.

    Args:
        session: SQLAlchemy session used for database operations.
        payment_gateway: Payment gateway used to initiate checkout.
        payment_data: Validated payment creation data provided in the request body.

    Returns:
        The newly created payment details along with the provider redirect URL.

    Raises:
        HTTPException: 404 if the order does not exist.
        HTTPException: 409 if the order is not pending.
        HTTPException: 422 if the order total is less than or equal to zero.
        HTTPException: 503 if Stripe credentials are not configured.
    """

    payment, redirect_url = create_payment(
        session=session,
        payment_gateway=payment_gateway,
        order_id=payment_data.order_id,
        return_url=PAYMENT_RETURN_URL,
        currency=PAYMENT_CURRENCY,
    )

    return PaymentResponse(
        id=payment.id,
        order_id=payment.order_id,
        provider=payment.provider,
        provider_reference=payment.provider_reference,
        status=payment.status,
        created_at=payment.created_at,
        redirect_url=redirect_url,
    )


@router.get(
    "/return",
    include_in_schema=False,
    status_code=status.HTTP_200_OK,
)
def payment_return_endpoint(
    checkout_session_id: str = Query(min_length=1),
) -> dict[str, str]:
    """Inform the client that they have returned to the app from Stripe Checkout.

    Args:
        checkout_session_id: Stripe Checkout Session identifier from query params.

    Returns:
        A confirmation message with the returned checkout session ID.
    """

    return {
        "message": "You have returned to the app",
        "checkout_session_id": checkout_session_id,
    }


@router.post(
    "/webhook",
    include_in_schema=False,
    status_code=status.HTTP_200_OK,
)
def stripe_webhook_endpoint(
    request: Request,
    session: SessionDep,
    payload: StripeWebhookPayloadDep,
) -> dict[str, bool]:
    """Receive and process Stripe webhook events.

    Args:
        request: Incoming FastAPI request containing the Stripe signature header.
        session: SQLAlchemy session used for database operations.
        payload: Raw request body bytes used for webhook signature verification.

    Returns:
        A dictionary acknowledging receipt of the webhook event.

    Raises:
        HTTPException: 400 if the Stripe signature is missing or invalid.
        HTTPException: 503 if Stripe credentials are not configured.
    """

    signature = request.headers.get("stripe-signature")

    if not signature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing Stripe signature.",
        )

    try:
        event = stripe.Webhook.construct_event(
            payload,
            signature,
            STRIPE_WEBHOOK_SECRET,
        )
    except (ValueError, stripe.SignatureVerificationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Stripe webhook payload or signature.",
        ) from exc

    event_type = event["type"]

    if event_type not in {
        "checkout.session.completed",
        "checkout.session.expired",
    }:
        return {"received": True}

    event_id = event["id"]
    checkout_session = event["data"]["object"]

    if event_type == "checkout.session.completed":
        complete_stripe_checkout_payment(
            session=session,
            checkout_session_id=checkout_session["id"],
            event_id=event_id,
            payment_status=checkout_session["payment_status"],
        )
    else:
        expire_stripe_checkout_payment(
            session=session,
            checkout_session_id=checkout_session["id"],
            event_id=event_id,
        )

    return {"received": True}
