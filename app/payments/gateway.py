"""Define the payment gateway interface."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class PaymentInitiationResult:
    """Represent the result of initiating a payment with a provider."""

    provider_reference: str
    redirect_url: str


class PaymentGateway(Protocol):
    """Define the interface for payment provider integrations."""

    provider_name: str

    def initiate_payment(
        self,
        *,
        payment_id: int,
        order_id: int,
        amount: Decimal,
        currency: str,
        return_url: str,
    ) -> PaymentInitiationResult:
        """Initiate a payment with the provider."""
        ...
