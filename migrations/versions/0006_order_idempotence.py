"""Créer la table des clés d'idempotence de la validation du panier.

Révision : 0006
Précédente : 0005
Créée le : 2026-12-23

``Idempotency-Key`` est obligatoire sur ``POST /store/v1/carts/{id}/complete``
(docs/interfaces.md, section 2.3) : la même clé rejoue la commande déjà créée.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "checkout_request",
        sa.Column("idempotency_key", sa.Text(), primary_key=True),
        sa.Column("cart_id", sa.Uuid(), nullable=False),
        sa.Column("order_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "length(idempotency_key) between 1 and 255", name="checkout_request_key_check"
        ),
        schema="order",
    )


def downgrade() -> None:
    op.drop_table("checkout_request", schema="order")
