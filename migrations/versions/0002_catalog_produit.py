"""Créer la table des produits du catalogue (N0 : un prix par produit, sans variantes).

Révision : 0002
Précédente : 0001
Créée le : 2026-12-20

Le prix est un Money en deux colonnes (ADR 0002) : le montant entier en unités mineures et le
code de devise. En N1, le prix partira dans le schéma ``pricing``.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "product",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("price_amount", sa.BigInteger(), nullable=False),
        sa.Column("price_currency", sa.CHAR(3), nullable=False),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("slug", name="product_slug_key"),
        sa.CheckConstraint(
            "status in ('draft', 'published', 'archived')", name="product_status_check"
        ),
        sa.CheckConstraint("price_amount >= 0", name="product_price_amount_check"),
        sa.CheckConstraint("price_currency ~ '^[A-Z]{3}$'", name="product_price_currency_check"),
        sa.CheckConstraint("length(btrim(title)) > 0", name="product_title_check"),
        schema="catalog",
    )
    # La vitrine liste les produits publiés dans l'ordre des identifiants (UUID v7).
    op.create_index(
        "product_published_idx",
        "product",
        ["id"],
        schema="catalog",
        postgresql_where=sa.text("status = 'published'"),
    )


def downgrade() -> None:
    op.drop_index("product_published_idx", table_name="product", schema="catalog")
    op.drop_table("product", schema="catalog")
