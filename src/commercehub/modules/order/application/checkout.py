"""Validation du panier : crée la commande ``pending_payment`` et son intention de paiement.

Tout se fait dans un même unit of work : la clé d'idempotence, la commande, le panier validé
et le paiement ``pending``. Le panier est verrouillé pendant la transaction ; avec l'unicité de
``cart_id`` en base, deux validations simultanées ne créent qu'une commande.

``Idempotency-Key`` (docs/interfaces.md, section 2.3) : la même clé pour le même panier rejoue
la commande déjà créée, avec son intention de paiement ; pour un autre panier, c'est une
erreur ``IDEMPOTENCY_KEY_REUSED``.
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from types import TracebackType
from typing import Protocol, Self

from commercehub.modules.cart.public import CartId, CartView
from commercehub.modules.order.domain.ids import OrderId
from commercehub.modules.order.domain.order import Order
from commercehub.modules.payment.public import PaymentIntentView
from commercehub.shared.errors import DomainError
from commercehub.shared.ids import EntityId
from commercehub.shared.money import Money


class IdempotencyKeyReused(DomainError):
    """Même clé d'idempotence pour une autre requête."""

    code = "IDEMPOTENCY_KEY_REUSED"
    status = 409
    title = "Clé d'idempotence déjà utilisée"


class OrderRepository(Protocol):
    def next_number(self) -> str:
        """Prochain numéro lisible (``CH-000123``), unique et croissant."""
        ...

    def add(self, order: Order) -> None: ...

    def get(self, order_id: OrderId, *, for_update: bool = False) -> Order | None: ...

    def update_status(self, order: Order) -> None: ...


@dataclass(frozen=True, slots=True)
class CheckoutRequest:
    cart_id: uuid.UUID
    order_id: uuid.UUID | None


class CheckoutRequests(Protocol):
    def claim(self, key: str, cart_id: CartId) -> CheckoutRequest | None:
        """Réserve la clé ; si elle l'était déjà, renvoie la requête enregistrée.

        Une requête concurrente avec la même clé attend la fin de la première transaction.
        """
        ...

    def attach(self, key: str, order_id: OrderId) -> None: ...


class Carts(Protocol):
    """Ce dont la commande a besoin du panier (fourni par ``cart.public.CartService``)."""

    def lock_for_checkout(self, cart_id: CartId) -> CartView: ...

    def mark_completed(self, cart_id: CartId, order_id: EntityId) -> None: ...


class Payments(Protocol):
    """Ce dont la commande a besoin du paiement (``payment.public.PaymentService``)."""

    def create_intent(
        self, order_id: uuid.UUID, amount: Money, *, idempotency_key: str, metadata: dict[str, str]
    ) -> PaymentIntentView: ...

    def get_intent(self, order_id: uuid.UUID) -> PaymentIntentView: ...


class CheckoutUnitOfWork(Protocol):
    # En lecture seule dans le protocole : une implémentation peut fournir un type plus précis.
    @property
    def orders(self) -> OrderRepository: ...

    @property
    def requests(self) -> CheckoutRequests: ...

    @property
    def carts(self) -> Carts: ...

    @property
    def payments(self) -> Payments: ...

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...


@dataclass(frozen=True, slots=True)
class Checkout:
    order: Order
    payment: PaymentIntentView
    replayed: bool = False


def place_order(
    uow: CheckoutUnitOfWork,
    cart_id: CartId,
    idempotency_key: str,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> Checkout:
    """Valide le panier ; refuse un panier inconnu, déjà validé ou vide."""
    with uow:
        previous = uow.requests.claim(idempotency_key, cart_id)
        if previous is not None:
            return _replay(uow, previous, cart_id)
        cart = uow.carts.lock_for_checkout(cart_id)
        order = Order.place(
            number=uow.orders.next_number(),
            cart_id=cart.cart_id,
            currency=cart.currency,
            lines=[
                (line.product_id, line.title, line.quantity, line.unit_price) for line in cart.lines
            ],
            placed_at=clock(),
            email=cart.email,
        )
        uow.orders.add(order)
        uow.carts.mark_completed(cart_id, order.id)
        uow.requests.attach(idempotency_key, order.id)
        # Stripe est appelé avant le commit. Si la transaction échoue ensuite, l'intention
        # créée reste inutilisée ; un nouvel essai sur le même panier, au même montant, la
        # retrouve grâce à la clé d'idempotence envoyée à Stripe.
        payment = uow.payments.create_intent(
            order.id.value,
            order.total,
            idempotency_key=f"commercehub-cart-{cart_id}-{order.total.amount}-{order.currency}",
            metadata={"cart_id": str(cart_id)},
        )
        uow.commit()
    return Checkout(order, payment)


def _replay(uow: CheckoutUnitOfWork, previous: CheckoutRequest, cart_id: CartId) -> Checkout:
    if previous.cart_id != cart_id.value or previous.order_id is None:
        raise IdempotencyKeyReused("Cette clé d'idempotence a servi pour un autre panier.")
    order = uow.orders.get(OrderId(previous.order_id))
    if order is None:  # impossible : la clé et la commande sont écrites ensemble
        raise RuntimeError(f"commande {previous.order_id} introuvable")
    return Checkout(order, uow.payments.get_intent(order.id.value), replayed=True)
