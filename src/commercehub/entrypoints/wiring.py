"""Assemblage des modules : units of work concrets, services croisés et événements.

C'est le seul endroit où l'infrastructure d'un module rencontre l'application d'un autre :
les modules ne se connaissent que par leur ``public.py`` (ADR 0001).
"""

import logging

from sqlalchemy import Connection

from commercehub.modules.cart.application.carts import CartRepository
from commercehub.modules.cart.infrastructure.repository import SqlCartRepository
from commercehub.modules.cart.public import CartService
from commercehub.modules.order.application.checkout import CheckoutRequests, OrderRepository
from commercehub.modules.order.application.payments import on_payment_succeeded
from commercehub.modules.order.infrastructure.repository import (
    SqlCheckoutRequests,
    SqlOrderRepository,
)
from commercehub.modules.payment.application.payments import (
    PaymentProvider,
    PaymentRepository,
    PaymentService,
    PaymentSucceeded,
    ProviderEvent,
    ProviderIntent,
    WebhookLog,
)
from commercehub.modules.payment.infrastructure.repository import (
    SqlPaymentRepository,
    SqlWebhookLog,
)
from commercehub.modules.payment.infrastructure.stripe_provider import StripePaymentProvider
from commercehub.shared.config import get_settings
from commercehub.shared.db import EngineSource, SqlUnitOfWork
from commercehub.shared.events import DomainEvent, EventPublisher
from commercehub.shared.money import Money

logger = logging.getLogger(__name__)


class SqlCartUnitOfWork(SqlUnitOfWork):
    """Implémente ``CartUnitOfWork``."""

    carts: CartRepository

    def _open(self, connection: Connection) -> None:
        self.carts = SqlCartRepository(connection)


class SqlCheckoutUnitOfWork(SqlUnitOfWork):
    """Implémente ``CheckoutUnitOfWork`` : commande, panier et paiement dans une transaction."""

    orders: OrderRepository
    requests: CheckoutRequests
    carts: CartService
    payments: PaymentService

    def __init__(self, engine: EngineSource, provider: PaymentProvider) -> None:
        super().__init__(engine)
        self._provider = provider

    def _open(self, connection: Connection) -> None:
        self.orders = SqlOrderRepository(connection)
        self.requests = SqlCheckoutRequests(connection)
        self.carts = CartService(SqlCartRepository(connection))
        self.payments = PaymentService(SqlPaymentRepository(connection), self._provider)


class InTransactionEvents:
    """Implémente ``EventPublisher`` pour N0 : chaque événement est traité tout de suite, sur
    la connexion de la transaction qui le publie. Tout est enregistré ensemble, ou rien.
    En N3, l'outbox prendra sa place (docs/architecture.md, section 3.2)."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def publish(self, event: DomainEvent) -> None:
        match event:
            case PaymentSucceeded():
                on_payment_succeeded(SqlOrderRepository(self._connection), event)
            case _:
                logger.debug("Aucun abonné à %s", event.TYPE)


class SqlWebhookUnitOfWork(SqlUnitOfWork):
    """Implémente ``WebhookUnitOfWork``."""

    payments: PaymentRepository
    webhooks: WebhookLog
    events: EventPublisher

    def _open(self, connection: Connection) -> None:
        self.payments = SqlPaymentRepository(connection)
        self.webhooks = SqlWebhookLog(connection)
        self.events = InTransactionEvents(connection)


class StripeFromSettings:
    """``StripePaymentProvider`` construit à la première utilisation, avec les clés de la
    configuration : l'application démarre sans elles (``GET /health``, catalogue)."""

    def __init__(self) -> None:
        self._provider: StripePaymentProvider | None = None

    def _get(self) -> StripePaymentProvider:
        if self._provider is None:
            settings = get_settings()
            secret = settings.stripe_secret_key
            webhook = settings.stripe_webhook_secret
            self._provider = StripePaymentProvider(
                secret.get_secret_value() if secret else None,
                webhook.get_secret_value() if webhook else None,
            )
        return self._provider

    def create_intent(
        self, amount: Money, *, idempotency_key: str, metadata: dict[str, str]
    ) -> ProviderIntent:
        return self._get().create_intent(amount, idempotency_key=idempotency_key, metadata=metadata)

    def retrieve_intent(self, provider_ref: str) -> ProviderIntent:
        return self._get().retrieve_intent(provider_ref)

    def parse_webhook(self, payload: bytes, signature: str | None) -> ProviderEvent:
        return self._get().parse_webhook(payload, signature)
