"""add payments table

Revision ID: 00e65c3e73cd
Revises: eaa72ece126b
Create Date: 2026-12-29 13:58:09.000466

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = "00e65c3e73cd"
down_revision: Union[str, Sequence[str], None] = "eaa72ece126b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("provider_reference", sa.String(length=255), nullable=True),
        sa.Column("status_update_event_id", sa.String(length=255), nullable=True),
        sa.Column(
            "status",
            sa.Enum("pending", "paid", "expired", name="payment_status"),
            server_default="pending",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("paid_at", sa.DateTime(), nullable=True),
        sa.Column("expired_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint(
            """
            (status = 'pending' AND paid_at IS NULL AND expired_at IS NULL AND status_update_event_id IS NULL) OR
            (status = 'paid' AND paid_at IS NOT NULL AND expired_at IS NULL AND status_update_event_id IS NOT NULL) OR
            (status = 'expired' AND expired_at IS NOT NULL AND paid_at IS NULL AND status_update_event_id IS NOT NULL)
            """,
            name="ck_payments_status_consistency",
        ),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "provider",
            "provider_reference",
            name="uq_payments_provider_and_reference",
        ),
        sa.UniqueConstraint(
            "provider",
            "status_update_event_id",
            name="uq_payments_provider_and_status_update_event_id",
        ),
    )
    op.create_index(
        op.f("ix_payments_order_id"), "payments", ["order_id"], unique=False
    )
    op.drop_column("orders", "paid_at")


def downgrade() -> None:
    """Downgrade schema."""

    op.add_column("orders", sa.Column("paid_at", sa.DateTime(), nullable=True))
    op.drop_index(op.f("ix_payments_order_id"), table_name="payments")
    op.drop_table("payments")
