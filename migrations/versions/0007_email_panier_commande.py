"""Ajouter l'e-mail de l'acheteur au panier et sa copie à la commande.

Révision : 0007
Précédente : 0006
Créée le : 2026-12-23

En N0, ``PATCH /store/v1/carts/{id}`` enregistre l'e-mail seul (les adresses arrivent en
N2). La commande en garde une copie : c'est le destinataire de la confirmation. Les deux
colonnes acceptent ``NULL``, pour les paniers et commandes créés avant cette migration.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("cart", sa.Column("email", sa.Text(), nullable=True), schema="cart")
    op.add_column("order", sa.Column("email", sa.Text(), nullable=True), schema="order")


def downgrade() -> None:
    op.drop_column("order", "email", schema="order")
    op.drop_column("cart", "email", schema="cart")
