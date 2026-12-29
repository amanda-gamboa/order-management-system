"""Define the Payment ORM model and its relationships."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import (CheckConstraint, DateTime, Enum, ForeignKey, Integer,
                        String, UniqueConstraint, func)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class PaymentStatus(StrEnum):
    """Define the possible statuses of a payment."""

    PENDING = "pending"
    PAID = "paid"
    EXPIRED = "expired"


class Payment(Base):
    """Represent a payment attempt associated with an order.

    Stores the payment provider, external reference, status,
    status update event, creation date, and status transition timestamps.
    """

    __tablename__ = "payments"

    __table_args__ = (
        UniqueConstraint(
            "provider",
            "provider_reference",
            name="uq_payments_provider_and_reference",
        ),
        UniqueConstraint(
            "provider",
            "status_update_event_id",
            name="uq_payments_provider_and_status_update_event_id",
        ),
        CheckConstraint(
            """
            (status = 'pending' AND paid_at IS NULL AND expired_at IS NULL AND status_update_event_id IS NULL) OR
            (status = 'paid' AND paid_at IS NOT NULL AND expired_at IS NULL AND status_update_event_id IS NOT NULL) OR
            (status = 'expired' AND expired_at IS NOT NULL AND paid_at IS NULL AND status_update_event_id IS NOT NULL)
            """,
            name="ck_payments_status_consistency",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id"),
        nullable=False,
        index=True,
    )
    provider: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    provider_reference: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    status_update_event_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    status: Mapped[PaymentStatus] = mapped_column(
        Enum(
            PaymentStatus,
            name="payment_status",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=PaymentStatus.PENDING,
        server_default=PaymentStatus.PENDING.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    paid_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )
    expired_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )
    order: Mapped["Order"] = relationship(
        back_populates="payments",
    )
