"""Créer la table des paiements et le journal des webhooks Stripe déjà traités.

Révision : 0005
Précédente : 0004
Créée le : 2026-12-23

``order_id`` désigne une commande sans clé étrangère (ADR 0001). ``processed_webhook`` sert à
dédupliquer : Stripe livre un webhook au moins une fois (docs/interfaces.md, section 7.1).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

STATUSES = (
    "'pending', 'authorized', 'captured', 'failed', 'canceled', 'partially_refunded', 'refunded'"
)


def upgrade() -> None:
    op.create_table(
        "payment",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("order_id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("provider_ref", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("captured_amount", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.CHAR(3), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.UniqueConstraint("provider_ref", name="payment_provider_ref_key"),
        sa.CheckConstraint(f"status in ({STATUSES})", name="payment_status_check"),
        sa.CheckConstraint(
            "amount >= 0 and captured_amount between 0 and amount", name="payment_amounts_check"
        ),
        sa.CheckConstraint("currency ~ '^[A-Z]{3}$'", name="payment_currency_check"),
        schema="payment",
    )
    op.create_index("payment_order_id_idx", "payment", ["order_id"], schema="payment")
    op.create_table(
        "processed_webhook",
        sa.Column("event_id", sa.Text(), primary_key=True),
        sa.Column("type", sa.Text(), nullable=False),
        sa.Column(
            "received_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="payment",
    )


def downgrade() -> None:
    op.drop_table("processed_webhook", schema="payment")
    op.drop_index("payment_order_id_idx", table_name="payment", schema="payment")
    op.drop_table("payment", schema="payment")
