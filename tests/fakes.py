"""Doubles en mémoire : units of work avec la même sémantique de transaction que PostgreSQL,
et un faux Stripe.

À l'ouverture, les repositories travaillent sur une copie du stockage ; ``commit()`` la
publie ; sans commit, tout est oublié. Le compteur des numéros de commande et les appels à
Stripe sont hors transaction, comme dans la réalité.
"""

import copy
import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from types import TracebackType
from typing import Self

from commercehub.modules.cart.domain.cart import Cart
from commercehub.modules.cart.domain.ids import CartId
from commercehub.modules.cart.public import CartService
from commercehub.modules.catalog.public import ProductId, ProductNotSellable, ProductView
from commercehub.modules.notification.public import EmailMessage, NotificationService
from commercehub.modules.order.application.checkout import CheckoutRequest
from commercehub.modules.order.application.payments import on_payment_succeeded
from commercehub.modules.order.domain.ids import OrderId
from commercehub.modules.order.domain.order import Order, format_number
from commercehub.modules.order.public import OrderPaid
from commercehub.modules.payment.application.payments import (
    PaymentService,
    PaymentSucceeded,
    ProviderEvent,
    ProviderIntent,
)
from commercehub.modules.payment.domain.payment import (
    InvalidWebhookSignature,
    Payment,
    PaymentProviderUnavailable,
)
from commercehub.shared.events import DomainEvent
from commercehub.shared.money import Money


@dataclass
class Store:
    carts: dict[CartId, Cart] = field(default_factory=dict)
    orders: dict[OrderId, Order] = field(default_factory=dict)
    requests: dict[str, CheckoutRequest] = field(default_factory=dict)
    payments: dict[str, Payment] = field(default_factory=dict)  # par provider_ref
    webhooks: set[str] = field(default_factory=set)
    last_number: int = 0
    commits: int = 0


class FakeCartRepository:
    def __init__(self, store: Store) -> None:
        self.store = store

    def add(self, cart: Cart) -> None:
        self.store.carts[cart.id] = copy.deepcopy(cart)

    def get(self, cart_id: CartId, *, for_update: bool = False) -> Cart | None:
        cart = self.store.carts.get(cart_id)
        return copy.deepcopy(cart) if cart else None

    def save(self, cart: Cart) -> None:
        assert cart.id in self.store.carts
        self.store.carts[cart.id] = copy.deepcopy(cart)


class FakeOrderRepository:
    def __init__(self, store: Store, numbers: Store) -> None:
        self.store = store
        self.numbers = numbers  # hors transaction, comme une séquence PostgreSQL

    def next_number(self) -> str:
        self.numbers.last_number += 1  # jamais remis en arrière, même si la transaction échoue
        return format_number(self.numbers.last_number)

    def add(self, order: Order) -> None:
        assert all(o.cart_id != order.cart_id for o in self.store.orders.values())
        self.store.orders[order.id] = order

    def get(self, order_id: OrderId, *, for_update: bool = False) -> Order | None:
        return self.store.orders.get(order_id)

    def update_status(self, order: Order) -> None:
        assert order.id in self.store.orders
        self.store.orders[order.id] = order


class FakeCheckoutRequests:
    def __init__(self, store: Store) -> None:
        self.store = store

    def claim(self, key: str, cart_id: CartId) -> CheckoutRequest | None:
        if key in self.store.requests:
            return self.store.requests[key]
        self.store.requests[key] = CheckoutRequest(cart_id.value, None)
        return None

    def attach(self, key: str, order_id: OrderId) -> None:
        self.store.requests[key] = CheckoutRequest(self.store.requests[key].cart_id, order_id.value)


class FakePaymentRepository:
    def __init__(self, store: Store) -> None:
        self.store = store

    def add(self, payment: Payment) -> None:
        assert payment.provider_ref not in self.store.payments
        self.store.payments[payment.provider_ref] = copy.deepcopy(payment)

    def get_by_order(self, order_id: uuid.UUID) -> Payment | None:
        found = [p for p in self.store.payments.values() if p.order_id == order_id]
        return copy.deepcopy(found[0]) if found else None

    def get_by_provider_ref(self, provider_ref: str, *, for_update: bool = False) -> Payment | None:
        payment = self.store.payments.get(provider_ref)
        return copy.deepcopy(payment) if payment else None

    def save(self, payment: Payment) -> None:
        self.store.payments[payment.provider_ref] = copy.deepcopy(payment)


class FakeWebhookLog:
    def __init__(self, store: Store) -> None:
        self.store = store

    def record(self, event_id: str, event_type: str) -> bool:
        if event_id in self.store.webhooks:
            return False
        self.store.webhooks.add(event_id)
        return True


class FakeStripe:
    """Faux Stripe : même clé d'idempotence, même intention. Un webhook est « signé » quand
    la signature vaut ``"valide"`` ; son corps est le JSON de ``webhook_body``."""

    def __init__(self) -> None:
        self.intents: dict[str, ProviderIntent] = {}  # par provider_ref
        self.by_key: dict[str, str] = {}
        self.available = True

    def create_intent(
        self, amount: Money, *, idempotency_key: str, metadata: dict[str, str]
    ) -> ProviderIntent:
        if not self.available:
            raise PaymentProviderUnavailable("Stripe injoignable (double de test).")
        if idempotency_key not in self.by_key:
            ref = f"pi_{len(self.intents) + 1:04d}"
            self.intents[ref] = ProviderIntent(ref, f"{ref}_secret_test", amount)
            self.by_key[idempotency_key] = ref
        return self.intents[self.by_key[idempotency_key]]

    def retrieve_intent(self, provider_ref: str) -> ProviderIntent:
        return self.intents[provider_ref]

    def parse_webhook(self, payload: bytes, signature: str | None) -> ProviderEvent:
        if signature != "valide":
            raise InvalidWebhookSignature("Signature Stripe invalide ou absente.")
        data = json.loads(payload)
        amount = data.get("amount_received")
        return ProviderEvent(
            id=data["id"],
            type=data["type"],
            provider_ref=data.get("provider_ref"),
            amount_received=Money(amount, data["currency"]) if amount is not None else None,
        )


def webhook_body(
    event_id: str, provider_ref: str, amount: int, event_type: str = "payment_intent.succeeded"
) -> bytes:
    return json.dumps(
        {
            "id": event_id,
            "type": event_type,
            "provider_ref": provider_ref,
            "amount_received": amount,
            "currency": "EUR",
        }
    ).encode()


def succeeded(
    event_id: str, provider_ref: str, amount: int, currency: str = "EUR"
) -> ProviderEvent:
    return ProviderEvent(
        event_id, "payment_intent.succeeded", provider_ref, Money(amount, currency)
    )


class _FakeUnitOfWork:
    def __init__(self, store: Store) -> None:
        self.store = store
        self.staged: Store | None = None
        self._after_commit: list[Callable[[], None]] = []

    def __enter__(self) -> Self:
        self.staged = copy.deepcopy(self.store)
        self._open(self.staged)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.staged = None
        self._after_commit.clear()

    def commit(self) -> None:
        assert self.staged is not None
        for name in ("carts", "orders", "requests", "payments", "webhooks"):
            setattr(self.store, name, getattr(self.staged, name))
        self.store.commits += 1
        self.staged = copy.deepcopy(self.store)
        self._open(self.staged)
        actions, self._after_commit = self._after_commit, []
        for action in actions:
            action()

    def after_commit(self, action: Callable[[], None]) -> None:
        self._after_commit.append(action)

    def _open(self, staged: Store) -> None:
        raise NotImplementedError


class FakeCartUnitOfWork(_FakeUnitOfWork):
    carts: FakeCartRepository

    def _open(self, staged: Store) -> None:
        self.carts = FakeCartRepository(staged)


class FakeCheckoutUnitOfWork(_FakeUnitOfWork):
    orders: FakeOrderRepository
    requests: FakeCheckoutRequests
    carts: CartService
    payments: PaymentService

    def __init__(self, store: Store, stripe: FakeStripe | None = None) -> None:
        super().__init__(store)
        self.stripe = stripe or FakeStripe()

    def _open(self, staged: Store) -> None:
        self.orders = FakeOrderRepository(staged, numbers=self.store)
        self.requests = FakeCheckoutRequests(staged)
        self.carts = CartService(FakeCartRepository(staged))
        self.payments = PaymentService(FakePaymentRepository(staged), self.stripe)


class FakeMailer:
    """Faux expéditeur : garde les messages ; ``broken`` simule une panne de Resend."""

    def __init__(self) -> None:
        self.sent: list[EmailMessage] = []
        self.broken = False

    def send(self, message: EmailMessage) -> None:
        if self.broken:
            raise ConnectionError("Resend injoignable (double de test)")
        self.sent.append(message)


class FakeEvents:
    """Comme ``InTransactionEvents`` : la commande réagit dans la même transaction, l'e-mail
    part après le commit."""

    def __init__(self, uow: FakeWebhookUnitOfWork, staged: Store) -> None:
        self.uow, self.staged = uow, staged

    def publish(self, event: DomainEvent) -> None:
        self.uow.published.append(event)  # gardée par l'unit of work : survit au commit
        if isinstance(event, PaymentSucceeded):
            on_payment_succeeded(FakeOrderRepository(self.staged, self.uow.store), self, event)
        elif isinstance(event, OrderPaid):
            paid = event

            def confirm() -> None:
                self.uow.notifications.on_order_paid(paid)

            self.uow.after_commit(confirm)


class FakeWebhookUnitOfWork(_FakeUnitOfWork):
    payments: FakePaymentRepository
    webhooks: FakeWebhookLog
    events: FakeEvents

    def __init__(self, store: Store, mailer: FakeMailer | None = None) -> None:
        super().__init__(store)
        self.published: list[DomainEvent] = []
        self.mailer = mailer or FakeMailer()
        self.notifications = NotificationService(self.mailer)

    def _open(self, staged: Store) -> None:
        self.payments = FakePaymentRepository(staged)
        self.webhooks = FakeWebhookLog(staged)
        self.events = FakeEvents(self, staged)


class FakeCatalog:
    def __init__(self, *products: ProductView) -> None:
        self.products = {p.product_id: p for p in products}

    def get_sellable(self, product_id: ProductId) -> ProductView:
        product = self.products.get(product_id)
        if product is None or not product.is_published:
            raise ProductNotSellable(f"Le produit {product_id} n'est pas en vente.")
        return product


def product_view(amount: int = 2990, currency: str = "EUR", title: str = "T-shirt") -> ProductView:
    return ProductView(ProductId.new(), title, Money(amount, currency), is_published=True)
