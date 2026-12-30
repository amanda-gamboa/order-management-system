"""Implement the payment gateway using Stripe Checkout."""

from decimal import Decimal

import stripe

from app.core.config import STRIPE_SECRET_KEY
from app.payments.gateway import PaymentInitiationResult

ZERO_DECIMAL_CURRENCIES = frozenset(
    {
        "bif",
        "clp",
        "djf",
        "gnf",
        "jpy",
        "kmf",
        "krw",
        "mga",
        "pyg",
        "rwf",
        "vnd",
        "vuv",
        "xaf",
        "xof",
        "xpf",
    }
)


def convert_to_stripe_amount(amount: Decimal, currency: str) -> int:
    """Convert an amount to the smallest currency unit expected by Stripe."""

    normalized_currency = currency.strip().lower()

    # Zero-decimal currencies are sent to Stripe without multiplying by 100.
    # Fractional amounts are not supported for these currencies.
    if normalized_currency in ZERO_DECIMAL_CURRENCIES:
        if amount != amount.to_integral_value():
            raise ValueError(
                f"{normalized_currency.upper()} does not support fractional amounts."
            )
        return int(amount)

    # ISK and UGX do not support fractional amounts either, but Stripe
    # requires them to be represented as two-decimal amounts for compatibility.
    if normalized_currency in {"isk", "ugx"} and amount != amount.to_integral_value():
        raise ValueError(
            f"{normalized_currency.upper()} does not support fractional amounts."
        )

    # Standard two-decimal currencies.
    # Multiplying by 100 shifts the decimal point two places; any remaining fraction means more than 2 decimals.
    scaled_amount = amount * Decimal("100")

    if scaled_amount != scaled_amount.to_integral_value():
        raise ValueError(
            f"{normalized_currency.upper()} supports at most two decimal places."
        )

    return int(scaled_amount)


class StripeGateway:
    """Implement payment operations using Stripe."""

    provider_name = "stripe"

    def __init__(self) -> None:
        if not STRIPE_SECRET_KEY:
            raise ValueError("Stripe secret key is not configured.")

        self._client = stripe.StripeClient(STRIPE_SECRET_KEY)

    def initiate_payment(
        self,
        *,
        payment_id: int,
        order_id: int,
        amount: Decimal,
        currency: str,
        return_url: str,
    ) -> PaymentInitiationResult:
        """Create a Stripe Checkout Session."""

        normalized_currency = currency.strip().lower()
        amount_in_stripe_units = convert_to_stripe_amount(amount, normalized_currency)

        checkout_params = {
            "mode": "payment",
            "allowed_payment_method_types": ["card"],
            "line_items": [
                {
                    "price_data": {
                        "currency": normalized_currency,
                        "product_data": {"name": f"Order #{order_id}"},
                        "unit_amount": amount_in_stripe_units,
                    },
                    "quantity": 1,
                }
            ],
            "success_url": return_url,
            "metadata": {
                "payment_id": str(payment_id),
                "order_id": str(order_id),
            },
        }

        session = self._client.v1.checkout.sessions.create(checkout_params)

        if not session.id or not session.url:
            raise RuntimeError("Stripe did not return a valid checkout session.")

        return PaymentInitiationResult(
            provider_reference=session.id,
            redirect_url=session.url,
        )
