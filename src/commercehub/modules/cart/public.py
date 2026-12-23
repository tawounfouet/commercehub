"""Interface publique du module cart.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie). Le module
order s'en sert pour valider un panier (docs/interfaces.md, section 5.2) : il lit un
``CartView`` et marque le panier validé, dans la même transaction que la création de la
commande.
"""

from dataclasses import dataclass

from commercehub.modules.cart.application.carts import CartRepository
from commercehub.modules.cart.domain.cart import (
    Cart,
    CartEmailRequired,
    CartEmpty,
    CartNotActive,
    CartNotFound,
    PriceNotFound,
)
from commercehub.modules.cart.domain.ids import CartId, CartLineId
from commercehub.modules.catalog.public import ProductId
from commercehub.shared.ids import EntityId
from commercehub.shared.money import Money


@dataclass(frozen=True, slots=True)
class CartLineView:
    line_id: CartLineId
    product_id: ProductId
    title: str
    quantity: int
    unit_price: Money


@dataclass(frozen=True, slots=True)
class CartView:
    cart_id: CartId
    currency: str
    lines: tuple[CartLineView, ...]
    total: Money
    email: str | None

    @classmethod
    def of(cls, cart: Cart) -> CartView:
        lines = tuple(
            CartLineView(
                line.id, line.product_id, line.product_title, line.quantity, line.unit_price
            )
            for line in cart.lines
        )
        return cls(cart.id, cart.currency, lines, cart.subtotal, cart.email)


class CartService:
    """Service du panier pour les autres modules, sur un repository déjà ouvert.

    Le repository est celui de l'unit of work de l'appelant : la validation du panier et la
    création de la commande sont dans la même transaction.
    """

    def __init__(self, repository: CartRepository) -> None:
        self._repository = repository

    def lock_for_checkout(self, cart_id: CartId) -> CartView:
        """Verrouille le panier et renvoie son contenu ; refuse un panier inactif ou vide."""
        cart = self._load(cart_id)
        cart.ensure_ready_for_checkout()
        return CartView.of(cart)

    def mark_completed(self, cart_id: CartId, order_id: EntityId) -> None:
        cart = self._load(cart_id)
        cart.mark_completed(order_id)
        self._repository.save(cart)

    def _load(self, cart_id: CartId) -> Cart:
        cart = self._repository.get(cart_id, for_update=True)
        if cart is None:
            raise CartNotFound(f"Le panier {cart_id} n'existe pas.")
        return cart


__all__ = [
    "CartEmailRequired",
    "CartEmpty",
    "CartId",
    "CartLineId",
    "CartLineView",
    "CartNotActive",
    "CartNotFound",
    "CartService",
    "CartView",
    "PriceNotFound",
]
