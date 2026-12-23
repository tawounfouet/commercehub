"""Repositories SQL du paiement, sur la connexion d'un unit of work."""

import uuid

import sqlalchemy as sa
from sqlalchemy import Connection
from sqlalchemy.dialects.postgresql import insert

from commercehub.modules.payment.domain.ids import PaymentId
from commercehub.modules.payment.domain.payment import Payment, PaymentStatus
from commercehub.modules.payment.infrastructure.tables import payment as payment_table
from commercehub.modules.payment.infrastructure.tables import processed_webhook
from commercehub.shared.money import Money


class SqlPaymentRepository:
    """Implémente ``PaymentRepository``."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def add(self, payment: Payment) -> None:
        self._connection.execute(payment_table.insert().values(**_row(payment)))

    def get_by_order(self, order_id: uuid.UUID) -> Payment | None:
        return self._one(payment_table.c.order_id == order_id)

    def get_by_provider_ref(self, provider_ref: str, *, for_update: bool = False) -> Payment | None:
        return self._one(payment_table.c.provider_ref == provider_ref, for_update=for_update)

    def save(self, payment: Payment) -> None:
        self._connection.execute(
            payment_table.update()
            .where(payment_table.c.id == payment.id.value)
            .values(status=payment.status.value, captured_amount=payment.captured_amount.amount)
        )

    def _one(
        self, condition: sa.ColumnElement[bool], *, for_update: bool = False
    ) -> Payment | None:
        query = sa.select(payment_table).where(condition)
        if for_update:
            query = query.with_for_update()
        row = self._connection.execute(query).mappings().first()
        if row is None:
            return None
        currency = row["currency"].strip()
        return Payment(
            id=PaymentId(row["id"]),
            order_id=row["order_id"],
            provider_ref=row["provider_ref"],
            amount=Money(row["amount"], currency),
            captured_amount=Money(row["captured_amount"], currency),
            created_at=row["created_at"],
            status=PaymentStatus(row["status"]),
            provider=row["provider"],
        )


def _row(payment: Payment) -> dict[str, object]:
    return {
        "id": payment.id.value,
        "order_id": payment.order_id,
        "provider": payment.provider,
        "provider_ref": payment.provider_ref,
        "status": payment.status.value,
        "amount": payment.amount.amount,
        "captured_amount": payment.captured_amount.amount,
        "currency": payment.amount.currency,
        "created_at": payment.created_at,
    }


class SqlWebhookLog:
    """Implémente ``WebhookLog``. Deux livraisons simultanées du même événement : la seconde
    attend la fin de la première transaction, puis voit le doublon."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def record(self, event_id: str, event_type: str) -> bool:
        statement = (
            insert(processed_webhook)
            .values(event_id=event_id, type=event_type)
            .on_conflict_do_nothing(index_elements=["event_id"])
            .returning(processed_webhook.c.event_id)
        )
        return self._connection.execute(statement).first() is not None
