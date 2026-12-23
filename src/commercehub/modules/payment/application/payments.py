"""Cas d'usage du paiement : créer l'intention, la relire, traiter les webhooks de Stripe."""

import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from types import TracebackType
from typing import Protocol, Self

from commercehub.modules.payment.domain.ids import PaymentId
from commercehub.modules.payment.domain.payment import Payment, PaymentNotFound
from commercehub.shared.events import DomainEvent, EventPublisher
from commercehub.shared.money import Money

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ProviderIntent:
    """Une intention de paiement chez le prestataire."""

    provider_ref: str
    client_secret: str
    amount: Money


@dataclass(frozen=True, slots=True)
class ProviderEvent:
    """Un webhook du prestataire, signature déjà vérifiée, réduit à ce qui nous sert."""

    id: str
    type: str
    provider_ref: str | None = None
    amount_received: Money | None = None


class PaymentProvider(Protocol):
    """Le prestataire de paiement (Stripe ; un double en mémoire dans les tests)."""

    def create_intent(
        self, amount: Money, *, idempotency_key: str, metadata: dict[str, str]
    ) -> ProviderIntent: ...

    def retrieve_intent(self, provider_ref: str) -> ProviderIntent: ...

    def parse_webhook(self, payload: bytes, signature: str | None) -> ProviderEvent:
        """Vérifie la signature et lit l'événement ; ``InvalidWebhookSignature`` sinon."""
        ...


class PaymentRepository(Protocol):
    def add(self, payment: Payment) -> None: ...

    def get_by_order(self, order_id: uuid.UUID) -> Payment | None: ...

    def get_by_provider_ref(
        self, provider_ref: str, *, for_update: bool = False
    ) -> Payment | None: ...

    def save(self, payment: Payment) -> None: ...


class WebhookLog(Protocol):
    def record(self, event_id: str, event_type: str) -> bool:
        """Note l'événement ; ``False`` s'il l'était déjà (doublon : ne rien refaire)."""
        ...


@dataclass(frozen=True, slots=True)
class PaymentIntentView:
    payment_id: PaymentId
    provider: str
    provider_ref: str
    client_secret: str
    amount: Money


@dataclass(frozen=True, slots=True, kw_only=True)
class PaymentSucceeded(DomainEvent):
    """Stripe a confirmé le paiement (``payment.succeeded``, docs/interfaces.md, section 6.3)."""

    TYPE = "payment.succeeded"

    payment_id: PaymentId
    order_id: uuid.UUID
    amount: Money


class PaymentService:
    """Service du paiement pour les autres modules, sur un repository déjà ouvert."""

    def __init__(
        self,
        repository: PaymentRepository,
        provider: PaymentProvider,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._repository = repository
        self._provider = provider
        self._clock = clock

    def create_intent(
        self, order_id: uuid.UUID, amount: Money, *, idempotency_key: str, metadata: dict[str, str]
    ) -> PaymentIntentView:
        """Crée l'intention chez Stripe et le paiement ``pending`` qui la suit."""
        intent = self._provider.create_intent(
            amount, idempotency_key=idempotency_key, metadata=metadata
        )
        payment = Payment.start(order_id, intent.provider_ref, amount, self._clock())
        self._repository.add(payment)
        return PaymentIntentView(
            payment.id, payment.provider, intent.provider_ref, intent.client_secret, amount
        )

    def get_intent(self, order_id: uuid.UUID) -> PaymentIntentView:
        """L'intention d'une commande, relue chez Stripe (le ``client_secret`` n'est pas stocké)."""
        payment = self._repository.get_by_order(order_id)
        if payment is None:
            raise PaymentNotFound(f"Aucun paiement pour la commande {order_id}.")
        intent = self._provider.retrieve_intent(payment.provider_ref)
        return PaymentIntentView(
            payment.id, payment.provider, payment.provider_ref, intent.client_secret, payment.amount
        )


class WebhookOutcome(StrEnum):
    PROCESSED = "processed"
    DUPLICATE = "duplicate"
    IGNORED = "ignored"


class WebhookUnitOfWork(Protocol):
    @property
    def payments(self) -> PaymentRepository: ...

    @property
    def webhooks(self) -> WebhookLog: ...

    @property
    def events(self) -> EventPublisher: ...

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...


HANDLED = {"payment_intent.succeeded"}
"""Événements traités en N0 ; les autres sont notés et ignorés (réponse 200)."""


def handle_provider_event(uow: WebhookUnitOfWork, event: ProviderEvent) -> WebhookOutcome:
    """Traite un webhook déjà authentifié. Rejouer le même événement ne change rien."""
    with uow:
        if not uow.webhooks.record(event.id, event.type):
            return WebhookOutcome.DUPLICATE
        outcome = WebhookOutcome.IGNORED
        if event.type in HANDLED and event.provider_ref and event.amount_received:
            payment = uow.payments.get_by_provider_ref(event.provider_ref, for_update=True)
            if payment is None:
                # Intention créée hors de CommerceHub, ou transaction annulée après sa création.
                logger.warning("Webhook %s : intention inconnue %s", event.id, event.provider_ref)
            elif payment.capture(event.amount_received):
                uow.payments.save(payment)
                uow.events.publish(
                    PaymentSucceeded(
                        payment_id=payment.id, order_id=payment.order_id, amount=payment.amount
                    )
                )
                outcome = WebhookOutcome.PROCESSED
        uow.commit()
    return outcome
