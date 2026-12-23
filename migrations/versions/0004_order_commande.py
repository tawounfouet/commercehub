"""Créer les tables de la commande et la séquence des numéros lisibles.

Révision : 0004
Précédente : 0003
Créée le : 2026-12-23

La table s'appelle ``order``, comme son schéma : mot réservé de SQL, SQLAlchemy le met entre
guillemets. ``cart_id`` est unique : une seule commande par panier (docs/modelisation.md,
section 8), garanti par la base même si deux validations arrivent en même temps.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.schema import CreateSequence, DropSequence

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

STATUSES = "'draft', 'pending_payment', 'paid', 'processing', 'shipped', 'completed', 'canceled'"


def upgrade() -> None:
    op.execute(CreateSequence(sa.Sequence("order_number_seq", schema="order")))
    op.create_table(
        "order",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("number", sa.Text(), nullable=False),
        sa.Column("cart_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("currency", sa.CHAR(3), nullable=False),
        sa.Column("subtotal", sa.BigInteger(), nullable=False),
        sa.Column("discount_total", sa.BigInteger(), nullable=False),
        sa.Column("tax_total", sa.BigInteger(), nullable=False),
        sa.Column("shipping_total", sa.BigInteger(), nullable=False),
        sa.Column("total", sa.BigInteger(), nullable=False),
        sa.Column("placed_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.UniqueConstraint("number", name="order_number_key"),
        sa.UniqueConstraint("cart_id", name="order_cart_id_key"),
        sa.CheckConstraint(f"status in ({STATUSES})", name="order_status_check"),
        sa.CheckConstraint("currency ~ '^[A-Z]{3}$'", name="order_currency_check"),
        sa.CheckConstraint(
            "total = subtotal - discount_total + tax_total + shipping_total",
            name="order_total_check",
        ),
        sa.CheckConstraint("subtotal >= 0 and total >= 0", name="order_amounts_check"),
        schema="order",
    )
    op.create_table(
        "order_line",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "order_id",
            sa.Uuid(),
            sa.ForeignKey("order.order.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("product_title", sa.Text(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_amount", sa.BigInteger(), nullable=False),
        sa.UniqueConstraint("order_id", "position", name="order_line_order_position_key"),
        sa.CheckConstraint("quantity > 0", name="order_line_quantity_check"),
        sa.CheckConstraint("unit_amount >= 0", name="order_line_unit_amount_check"),
        schema="order",
    )


def downgrade() -> None:
    op.drop_table("order_line", schema="order")
    op.drop_table("order", schema="order")
    op.execute(DropSequence(sa.Sequence("order_number_seq", schema="order")))
