"""Validation du panier : crée la commande ``pending_payment`` et fige le panier.

Les deux écritures sont dans le même unit of work : une commande n'existe jamais sans que son
panier soit validé, et inversement. Le panier est verrouillé pendant la transaction ; avec
l'unicité de ``cart_id`` en base, deux validations simultanées ne créent qu'une commande.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from types import TracebackType
from typing import Protocol, Self

from commercehub.modules.cart.public import CartId, CartView
from commercehub.modules.order.domain.ids import OrderId
from commercehub.modules.order.domain.order import Order
from commercehub.shared.ids import EntityId


class OrderRepository(Protocol):
    def next_number(self) -> str:
        """Prochain numéro lisible (``CH-000123``), unique et croissant."""
        ...

    def add(self, order: Order) -> None: ...

    def get(self, order_id: OrderId) -> Order | None: ...


class Carts(Protocol):
    """Ce dont la commande a besoin du panier (fourni par ``cart.public.CartService``)."""

    def lock_for_checkout(self, cart_id: CartId) -> CartView: ...

    def mark_completed(self, cart_id: CartId, order_id: EntityId) -> None: ...


class CheckoutUnitOfWork(Protocol):
    # En lecture seule dans le protocole : une implémentation peut fournir un type plus précis.
    @property
    def orders(self) -> OrderRepository: ...

    @property
    def carts(self) -> Carts: ...

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...


def place_order(
    uow: CheckoutUnitOfWork,
    cart_id: CartId,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> Order:
    """Valide le panier ; refuse un panier inconnu, déjà validé ou vide."""
    with uow:
        cart = uow.carts.lock_for_checkout(cart_id)
        order = Order.place(
            number=uow.orders.next_number(),
            cart_id=cart.cart_id,
            currency=cart.currency,
            lines=[
                (line.product_id, line.title, line.quantity, line.unit_price) for line in cart.lines
            ],
            placed_at=clock(),
        )
        uow.orders.add(order)
        uow.carts.mark_completed(cart_id, order.id)
        uow.commit()
    return order
