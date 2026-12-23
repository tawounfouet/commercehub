"""Doubles en mémoire des units of work : même sémantique de transaction que PostgreSQL.

À l'ouverture, les repositories travaillent sur une copie du stockage ; ``commit()`` la
publie ; sans commit, tout est oublié.
"""

import copy
from dataclasses import dataclass, field
from types import TracebackType
from typing import Self

from commercehub.modules.cart.domain.cart import Cart
from commercehub.modules.cart.domain.ids import CartId
from commercehub.modules.cart.public import CartService
from commercehub.modules.catalog.public import ProductId, ProductNotSellable, ProductView
from commercehub.modules.order.domain.ids import OrderId
from commercehub.modules.order.domain.order import Order, format_number
from commercehub.shared.money import Money


@dataclass
class Store:
    carts: dict[CartId, Cart] = field(default_factory=dict)
    orders: dict[OrderId, Order] = field(default_factory=dict)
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

    def get(self, order_id: OrderId) -> Order | None:
        return self.store.orders.get(order_id)


class _FakeUnitOfWork:
    def __init__(self, store: Store) -> None:
        self.store = store
        self.staged: Store | None = None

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

    def commit(self) -> None:
        assert self.staged is not None
        self.store.carts, self.store.orders = self.staged.carts, self.staged.orders
        self.store.commits += 1
        self.staged = copy.deepcopy(self.store)
        self._open(self.staged)

    def _open(self, staged: Store) -> None:
        raise NotImplementedError


class FakeCartUnitOfWork(_FakeUnitOfWork):
    carts: FakeCartRepository

    def _open(self, staged: Store) -> None:
        self.carts = FakeCartRepository(staged)


class FakeCheckoutUnitOfWork(_FakeUnitOfWork):
    orders: FakeOrderRepository
    carts: CartService

    def _open(self, staged: Store) -> None:
        self.orders = FakeOrderRepository(staged, numbers=self.store)
        self.carts = CartService(FakeCartRepository(staged))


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
