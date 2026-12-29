"""Define Pydantic schemas for payment data validation."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.payment import PaymentStatus


class PaymentCreate(BaseModel):
    """Validate payment data submitted when initiating a payment.

    Requires a positive order ID.
    """

    order_id: int = Field(gt=0)


class PaymentResponse(BaseModel):
    """Define payment data returned to the client.

    Includes database-generated fields, provider details,
    current status, and the checkout redirect URL.
    """

    id: int
    order_id: int
    provider: str
    provider_reference: str
    status: PaymentStatus
    created_at: datetime
    redirect_url: str
