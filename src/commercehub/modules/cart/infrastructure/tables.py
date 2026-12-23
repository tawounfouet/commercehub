"""Tables du schéma ``cart`` (la migration fait foi ; un test vérifie l'alignement)."""

import sqlalchemy as sa

metadata = sa.MetaData(schema="cart")

cart = sa.Table(
    "cart",
    metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("status", sa.Text(), nullable=False),
    sa.Column("currency", sa.CHAR(3), nullable=False),
    sa.Column("order_id", sa.Uuid(), nullable=True),
    sa.Column("email", sa.Text(), nullable=True),
    sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
)

cart_line = sa.Table(
    "cart_line",
    metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("cart_id", sa.Uuid(), sa.ForeignKey(cart.c.id), nullable=False),
    sa.Column("position", sa.Integer(), nullable=False),
    sa.Column("product_id", sa.Uuid(), nullable=False),
    sa.Column("product_title", sa.Text(), nullable=False),
    sa.Column("quantity", sa.Integer(), nullable=False),
    sa.Column("unit_amount", sa.BigInteger(), nullable=False),
)
