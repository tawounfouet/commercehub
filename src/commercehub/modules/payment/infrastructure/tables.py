"""Tables du schéma ``payment`` (la migration fait foi ; un test vérifie l'alignement)."""

import sqlalchemy as sa

metadata = sa.MetaData(schema="payment")

payment = sa.Table(
    "payment",
    metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("order_id", sa.Uuid(), nullable=False),
    sa.Column("provider", sa.Text(), nullable=False),
    sa.Column("provider_ref", sa.Text(), nullable=False, unique=True),
    sa.Column("status", sa.Text(), nullable=False),
    sa.Column("amount", sa.BigInteger(), nullable=False),
    sa.Column("captured_amount", sa.BigInteger(), nullable=False),
    sa.Column("currency", sa.CHAR(3), nullable=False),
    sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
)

processed_webhook = sa.Table(
    "processed_webhook",
    metadata,
    sa.Column("event_id", sa.Text(), primary_key=True),
    sa.Column("type", sa.Text(), nullable=False),
    sa.Column("received_at", sa.TIMESTAMP(timezone=True), nullable=False),
)
