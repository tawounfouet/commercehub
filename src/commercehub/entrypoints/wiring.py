"""Assemblage des modules : les units of work concrets et les services croisés.

C'est le seul endroit où l'infrastructure d'un module rencontre l'application d'un autre :
les modules ne se connaissent que par leur ``public.py`` (ADR 0001).
"""

from sqlalchemy import Connection

from commercehub.modules.cart.application.carts import CartRepository
from commercehub.modules.cart.infrastructure.repository import SqlCartRepository
from commercehub.modules.cart.public import CartService
from commercehub.modules.order.application.checkout import OrderRepository
from commercehub.modules.order.infrastructure.repository import SqlOrderRepository
from commercehub.shared.db import SqlUnitOfWork


class SqlCartUnitOfWork(SqlUnitOfWork):
    """Implémente ``CartUnitOfWork``."""

    carts: CartRepository

    def _open(self, connection: Connection) -> None:
        self.carts = SqlCartRepository(connection)


class SqlCheckoutUnitOfWork(SqlUnitOfWork):
    """Implémente ``CheckoutUnitOfWork`` : commande et panier sur la même transaction."""

    orders: OrderRepository
    carts: CartService

    def _open(self, connection: Connection) -> None:
        self.orders = SqlOrderRepository(connection)
        self.carts = CartService(SqlCartRepository(connection))
