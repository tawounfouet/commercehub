"""Tables du schéma ``order`` (la migration fait foi ; un test vérifie l'alignement)."""

import sqlalchemy as sa

metadata = sa.MetaData(schema="order")

order_number_seq = sa.Sequence("order_number_seq", metadata=metadata)

order = sa.Table(
    "order",
    metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("number", sa.Text(), nullable=False, unique=True),
    sa.Column("cart_id", sa.Uuid(), nullable=False, unique=True),
    sa.Column("status", sa.Text(), nullable=False),
    sa.Column("currency", sa.CHAR(3), nullable=False),
    sa.Column("subtotal", sa.BigInteger(), nullable=False),
    sa.Column("discount_total", sa.BigInteger(), nullable=False),
    sa.Column("tax_total", sa.BigInteger(), nullable=False),
    sa.Column("shipping_total", sa.BigInteger(), nullable=False),
    sa.Column("total", sa.BigInteger(), nullable=False),
    sa.Column("placed_at", sa.TIMESTAMP(timezone=True), nullable=False),
    sa.Column("email", sa.Text(), nullable=True),
)

order_line = sa.Table(
    "order_line",
    metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("order_id", sa.Uuid(), sa.ForeignKey(order.c.id), nullable=False),
    sa.Column("position", sa.Integer(), nullable=False),
    sa.Column("product_id", sa.Uuid(), nullable=False),
    sa.Column("product_title", sa.Text(), nullable=False),
    sa.Column("quantity", sa.Integer(), nullable=False),
    sa.Column("unit_amount", sa.BigInteger(), nullable=False),
)

checkout_request = sa.Table(
    "checkout_request",
    metadata,
    sa.Column("idempotency_key", sa.Text(), primary_key=True),
    sa.Column("cart_id", sa.Uuid(), nullable=False),
    sa.Column("order_id", sa.Uuid(), nullable=True),
    sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
)
