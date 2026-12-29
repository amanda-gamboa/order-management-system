"""Implement business logic for payment operations."""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import (InvalidPaymentAmountError, OrderNotFoundError,
                                 OrderNotPayableError)
from app.models.order import OrderStatus
from app.models.payment import Payment, PaymentStatus
from app.payments.gateway import PaymentGateway
from app.repositories.order_repository import get_orders_by_id, mark_order_paid
from app.repositories.payment_repository import (
    add_payment, get_payment_by_provider_reference, mark_payment_expired,
    mark_payment_paid)

# Payment initiation


def create_payment(
    session: Session,
    payment_gateway: PaymentGateway,
    order_id: int,
    return_url: str,
    currency: str,
) -> tuple[Payment, str]:
    """Create a payment and initiate it with the payment provider.

    Validate that the order exists, is pending, and has a positive total,
    persist a new pending payment, and initiate a checkout session with
    the configured payment gateway.

    Args:
        session: SQLAlchemy session used for database operations.
        payment_gateway: Payment gateway implementation used to initiate checkout.
        order_id: ID of the order to be paid.
        return_url: URL to which the customer is redirected after checkout.
        currency: Three-letter ISO currency code.

    Returns:
        A tuple containing the created Payment instance and the checkout
        redirect URL.

    Raises:
        OrderNotFoundError: If the order does not exist.
        OrderNotPayableError: If the order is not in PENDING status.
        InvalidPaymentAmountError: If the order total is less than or equal to zero.
    """

    # The order ID is wrapped in a list to meet the repository's input requirements.
    order_list = get_orders_by_id(session, [order_id], for_update=True)

    if not order_list:
        raise OrderNotFoundError(f"Order {order_id} not found.")

    order = order_list[0]

    if order.status != OrderStatus.PENDING:
        raise OrderNotPayableError(
            f"Only pending orders can be paid. Current order status: {order.status}"
        )

    if order.total <= Decimal("0"):
        raise InvalidPaymentAmountError("The order total must be greater than zero.")

    payment = Payment(
        order_id=order.id,
        provider=payment_gateway.provider_name,
        status=PaymentStatus.PENDING,
    )

    add_payment(session, payment)

    initiation_result = payment_gateway.initiate_payment(
        payment_id=payment.id,
        order_id=order.id,
        amount=order.total,
        currency=currency,
        return_url=return_url,
    )

    payment.provider_reference = initiation_result.provider_reference

    return payment, initiation_result.redirect_url


# Stripe Checkout webhook handlers


def complete_stripe_checkout_payment(
    session: Session,
    checkout_session_id: str,
    event_id: str,
    payment_status: str,
) -> None:
    """Complete a Stripe Checkout payment and mark its associated order as paid.

    Ensure idempotency for duplicate webhook events and validate that the
    payment is in a clean pending state before transitioning both the payment
    and the order to PAID.

    Args:
        session: SQLAlchemy session used for database operations.
        checkout_session_id: Stripe Checkout Session identifier.
        event_id: Unique Stripe webhook event identifier.
        payment_status: Payment status reported by the Stripe session object.

    Raises:
        RuntimeError: If the payment status is not paid, the payment does not
            exist, the payment state is invalid, or the payment or order update fails.
    """

    if payment_status != "paid":
        raise RuntimeError(
            f"Stripe Checkout session {checkout_session_id} has unexpected payment status: {payment_status}."
        )

    payment = get_payment_by_provider_reference(
        session,
        provider="stripe",
        provider_reference=checkout_session_id,
        for_update=True,
    )

    if payment is None:
        raise RuntimeError(
            f"Stripe Checkout session has no matching payment: {checkout_session_id}"
        )

    # Ignore duplicate webhook events
    if (
        payment.status_update_event_id == event_id
        and payment.status == PaymentStatus.PAID
    ):
        return

    # Ensure payment is clean and pending before transition
    if not (
        payment.status == PaymentStatus.PENDING
        and payment.status_update_event_id is None
    ):
        raise RuntimeError(
            f"Invalid state for payment {payment.id}: status={payment.status}, event={event_id}, recorded_event={payment.status_update_event_id}."
        )

    # Update payment and order state to paid
    payment_updated = mark_payment_paid(session, payment.id, event_id)

    if not payment_updated:
        raise RuntimeError(f"Could not mark payment {payment.id} as paid.")

    order_updated = mark_order_paid(session, payment.order_id)

    if not order_updated:
        raise RuntimeError(f"Could not mark order {payment.order_id} as paid.")


def expire_stripe_checkout_payment(
    session: Session,
    checkout_session_id: str,
    event_id: str,
) -> None:
    """Expire a Stripe Checkout payment.

    Ensure idempotency for duplicate webhook events and validate that the
    payment is in a clean pending state before transitioning it to EXPIRED.

    Args:
        session: SQLAlchemy session used for database operations.
        checkout_session_id: Stripe Checkout Session identifier.
        event_id: Unique Stripe webhook event identifier.

    Raises:
        RuntimeError: If the payment does not exist, the payment state is
            invalid, or the payment update fails.
    """

    payment = get_payment_by_provider_reference(
        session,
        provider="stripe",
        provider_reference=checkout_session_id,
        for_update=True,
    )

    if payment is None:
        raise RuntimeError(
            f"Stripe Checkout session has no matching payment: {checkout_session_id}"
        )

    # Ignore duplicate webhook events
    if (
        payment.status_update_event_id == event_id
        and payment.status == PaymentStatus.EXPIRED
    ):
        return

    # Ensure payment is clean and pending before transition
    if not (
        payment.status == PaymentStatus.PENDING
        and payment.status_update_event_id is None
    ):
        raise RuntimeError(
            f"Invalid state for payment {payment.id}: status={payment.status}, event={event_id}, recorded_event={payment.status_update_event_id}."
        )

    # Update payment state to expired
    payment_updated = mark_payment_expired(session, payment.id, event_id)

    if not payment_updated:
        raise RuntimeError(f"Could not mark payment {payment.id} as expired.")
