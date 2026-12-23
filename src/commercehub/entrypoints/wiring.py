"""Assemblage des modules : units of work concrets, services croisés et événements.

C'est le seul endroit où l'infrastructure d'un module rencontre l'application d'un autre :
les modules ne se connaissent que par leur ``public.py`` (ADR 0001).
"""

import logging
from collections.abc import Callable

from sqlalchemy import Connection

from commercehub.modules.cart.application.carts import CartRepository
from commercehub.modules.cart.infrastructure.repository import SqlCartRepository
from commercehub.modules.cart.public import CartService
from commercehub.modules.notification.application.emails import EmailMessage
from commercehub.modules.notification.infrastructure.senders import (
    LoggingEmailSender,
    ResendEmailSender,
)
from commercehub.modules.notification.public import EmailSender, NotificationService
from commercehub.modules.order.application.checkout import CheckoutRequests, OrderRepository
from commercehub.modules.order.application.payments import on_payment_succeeded
from commercehub.modules.order.infrastructure.repository import (
    SqlCheckoutRequests,
    SqlOrderRepository,
)
from commercehub.modules.order.public import OrderPaid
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
    """Implémente ``EventPublisher`` pour N0, sans outbox. Qui écoute quoi :

    - ``PaymentSucceeded`` : la commande passe à ``paid``, sur la connexion de la transaction
      qui publie (tout est enregistré ensemble, ou rien) ;
    - ``OrderPaid`` : la confirmation par e-mail part **après** le commit. Un échec d'envoi ne
      défait pas le paiement, et un webhook rejoué ne renvoie pas l'e-mail.

    En N3, l'outbox prendra sa place (docs/architecture.md, section 3.2) : les modules ne
    changeront pas.
    """

    def __init__(
        self,
        connection: Connection,
        after_commit: Callable[[Callable[[], None]], None],
        notifications: NotificationService,
    ) -> None:
        self._connection = connection
        self._after_commit = after_commit
        self._notifications = notifications

    def publish(self, event: DomainEvent) -> None:
        match event:
            case PaymentSucceeded():
                on_payment_succeeded(SqlOrderRepository(self._connection), self, event)
            case OrderPaid():
                paid = event

                def confirm() -> None:
                    self._notifications.on_order_paid(paid)

                self._after_commit(confirm)
            case _:
                logger.debug("Aucun abonné à %s", event.TYPE)


class SqlWebhookUnitOfWork(SqlUnitOfWork):
    """Implémente ``WebhookUnitOfWork``."""

    payments: PaymentRepository
    webhooks: WebhookLog
    events: EventPublisher

    def __init__(self, engine: EngineSource, notifications: NotificationService) -> None:
        super().__init__(engine)
        self._notifications = notifications

    def _open(self, connection: Connection) -> None:
        self.payments = SqlPaymentRepository(connection)
        self.webhooks = SqlWebhookLog(connection)
        self.events = InTransactionEvents(connection, self.after_commit, self._notifications)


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


class EmailFromSettings:
    """L'expéditeur d'e-mails de la configuration, choisi au premier envoi : Resend avec
    ``RESEND_API_KEY``, sinon le journal (développement)."""

    def __init__(self) -> None:
        self._sender: EmailSender | None = None

    def send(self, message: EmailMessage) -> None:
        if self._sender is None:
            settings = get_settings()
            key = settings.resend_api_key
            if key:
                self._sender = ResendEmailSender(key.get_secret_value(), settings.email_from)
            else:
                logger.warning("RESEND_API_KEY absente : les e-mails vont dans le journal")
                self._sender = LoggingEmailSender()
        self._sender.send(message)
