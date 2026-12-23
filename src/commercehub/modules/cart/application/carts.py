"""Cas d'usage du panier : créer, lire, ajouter une ligne.

Chaque cas d'usage ouvre un unit of work : tout est enregistré, ou rien.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from types import TracebackType
from typing import Protocol, Self

from commercehub.modules.cart.domain.cart import Cart, CartLine, CartNotFound
from commercehub.modules.cart.domain.ids import CartId
from commercehub.modules.catalog.public import ProductId, ProductView


class CartRepository(Protocol):
    def add(self, cart: Cart) -> None: ...

    def get(self, cart_id: CartId, *, for_update: bool = False) -> Cart | None:
        """Le panier ; ``for_update`` le verrouille jusqu'à la fin de la transaction."""
        ...

    def save(self, cart: Cart) -> None:
        """Enregistre le statut et les lignes d'un panier déjà ajouté."""
        ...


class Catalog(Protocol):
    """Ce dont le panier a besoin du catalogue (fourni par ``catalog.public.CatalogService``)."""

    def get_sellable(self, product_id: ProductId) -> ProductView: ...


class CartUnitOfWork(Protocol):
    @property
    def carts(self) -> CartRepository: ...

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...


Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


def create_cart(uow: CartUnitOfWork, currency: str = "EUR", clock: Clock = utc_now) -> Cart:
    cart = Cart.new(currency, clock())
    with uow:
        uow.carts.add(cart)
        uow.commit()
    return cart


def get_cart(uow: CartUnitOfWork, cart_id: CartId) -> Cart:
    with uow:
        return _load(uow, cart_id)


def add_line(
    uow: CartUnitOfWork,
    catalog: Catalog,
    cart_id: CartId,
    product_id: ProductId,
    quantity: int,
) -> tuple[Cart, CartLine]:
    """Ajoute un produit au panier, au prix du catalogue à cet instant."""
    product = catalog.get_sellable(product_id)
    with uow:
        cart = _load(uow, cart_id, for_update=True)
        line = cart.add(product.product_id, product.title, product.price, quantity)
        uow.carts.save(cart)
        uow.commit()
    return cart, line


def set_email(uow: CartUnitOfWork, cart_id: CartId, email: str) -> Cart:
    with uow:
        cart = _load(uow, cart_id, for_update=True)
        cart.set_email(email)
        uow.carts.save(cart)
        uow.commit()
    return cart


def _load(uow: CartUnitOfWork, cart_id: CartId, *, for_update: bool = False) -> Cart:
    cart = uow.carts.get(cart_id, for_update=for_update)
    if cart is None:
        raise CartNotFound(f"Le panier {cart_id} n'existe pas.")
    return cart
