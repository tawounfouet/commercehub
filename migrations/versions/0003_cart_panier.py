"""Créer les tables du panier : le panier et ses lignes au prix figé.

Révision : 0003
Précédente : 0002
Créée le : 2026-12-23

``product_id`` et ``order_id`` désignent des lignes d'autres schémas : pas de clé étrangère
entre modules (ADR 0001), seulement entre le panier et ses lignes.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cart",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("currency", sa.CHAR(3), nullable=False),
        sa.Column("order_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status in ('active', 'completed', 'abandoned')", name="cart_status_check"
        ),
        sa.CheckConstraint("currency ~ '^[A-Z]{3}$'", name="cart_currency_check"),
        sa.CheckConstraint(
            "(status = 'completed') = (order_id is not null)", name="cart_order_id_check"
        ),
        schema="cart",
    )
    op.create_table(
        "cart_line",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "cart_id",
            sa.Uuid(),
            sa.ForeignKey("cart.cart.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("product_title", sa.Text(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_amount", sa.BigInteger(), nullable=False),
        sa.UniqueConstraint("cart_id", "product_id", name="cart_line_cart_product_key"),
        sa.UniqueConstraint("cart_id", "position", name="cart_line_cart_position_key"),
        sa.CheckConstraint("quantity between 1 and 999", name="cart_line_quantity_check"),
        sa.CheckConstraint("unit_amount >= 0", name="cart_line_unit_amount_check"),
        schema="cart",
    )


def downgrade() -> None:
    op.drop_table("cart_line", schema="cart")
    op.drop_table("cart", schema="cart")
