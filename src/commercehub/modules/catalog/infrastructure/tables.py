"""Tables du schéma ``catalog``, décrites avec SQLAlchemy Core.

La source de vérité du schéma est la migration Alembic ; ces déclarations servent aux requêtes
et doivent rester alignées (un test d'intégration le vérifie).
"""

import sqlalchemy as sa

metadata = sa.MetaData(schema="catalog")

product = sa.Table(
    "product",
    metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("title", sa.Text(), nullable=False),
    sa.Column("slug", sa.Text(), nullable=False, unique=True),
    sa.Column("status", sa.Text(), nullable=False),
    sa.Column("price_amount", sa.BigInteger(), nullable=False),
    sa.Column("price_currency", sa.CHAR(3), nullable=False),
    sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
)
