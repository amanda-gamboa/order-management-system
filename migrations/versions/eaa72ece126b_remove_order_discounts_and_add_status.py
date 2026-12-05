"""remove_order_discounts_and_add_status

Revision ID: eaa72ece126b
Revises: 1729cfe75107
Create Date: 2026-12-04 19:50:36.549801

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = "eaa72ece126b"
down_revision: Union[str, Sequence[str], None] = "1729cfe75107"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.drop_constraint("ck_orders_subtotal_nonnegative", "orders", type_="check")
    op.drop_constraint("ck_orders_discount_nonnegative", "orders", type_="check")
    op.drop_constraint(
        "ck_orders_discount_not_exceed_subtotal", "orders", type_="check"
    )
    op.drop_constraint(
        "ck_orders_total_matches_subtotal_minus_discount",
        "orders",
        type_="check",
    )

    op.add_column(
        "orders",
        sa.Column(
            "status",
            sa.Enum("pending", "paid", "cancelled", name="order_status"),
            server_default="pending",
            nullable=False,
        ),
    )
    op.add_column(
        "orders",
        sa.Column("paid_at", sa.DateTime(), nullable=True),
    )

    op.drop_column("orders", "subtotal")
    op.drop_column("orders", "discount")


def downgrade() -> None:
    """Downgrade schema."""

    op.add_column(
        "orders",
        sa.Column(
            "subtotal",
            mysql.DECIMAL(precision=10, scale=2),
            nullable=True,
        ),
    )
    op.add_column(
        "orders",
        sa.Column(
            "discount",
            mysql.DECIMAL(precision=10, scale=2),
            nullable=True,
        ),
    )

    op.execute(sa.text("UPDATE orders SET subtotal = total, discount = 0.00"))

    op.alter_column(
        "orders",
        "subtotal",
        existing_type=mysql.DECIMAL(precision=10, scale=2),
        nullable=False,
    )
    op.alter_column(
        "orders",
        "discount",
        existing_type=mysql.DECIMAL(precision=10, scale=2),
        nullable=False,
    )

    op.drop_column("orders", "paid_at")
    op.drop_column("orders", "status")

    op.create_check_constraint(
        "ck_orders_subtotal_nonnegative",
        "orders",
        "subtotal >= 0",
    )
    op.create_check_constraint(
        "ck_orders_discount_nonnegative",
        "orders",
        "discount >= 0",
    )
    op.create_check_constraint(
        "ck_orders_discount_not_exceed_subtotal",
        "orders",
        "discount <= subtotal",
    )
    op.create_check_constraint(
        "ck_orders_total_matches_subtotal_minus_discount",
        "orders",
        "total = subtotal - discount",
    )
