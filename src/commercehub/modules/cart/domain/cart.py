"""Le panier : des lignes au prix figé à l'ajout, dans une seule devise.

Le panier est un agrégat : on ne modifie ses lignes qu'à travers lui, et il garantit ses
invariants (docs/modelisation.md, sections 7.3 et 8).
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from commercehub.modules.cart.domain.ids import CartId, CartLineId
from commercehub.modules.catalog.public import ProductId
from commercehub.shared.errors import DomainError, InvalidRequest, NotFound
from commercehub.shared.ids import EntityId
from commercehub.shared.money import Money, sum_money

MAX_QUANTITY = 999
"""Quantité maximale d'une ligne (docs/interfaces.md, section 3.4)."""


class CartStatus(StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class CartNotFound(NotFound):
    """Panier inconnu."""


class CartNotActive(DomainError):
    """Panier déjà validé ou expiré."""

    code = "CART_NOT_ACTIVE"
    status = 409
    title = "Panier inactif"


class CartEmpty(DomainError):
    """Validation d'un panier sans ligne."""

    code = "CART_EMPTY"
    status = 409
    title = "Panier vide"


class PriceNotFound(DomainError):
    """Aucun prix du produit dans la devise du panier.

    En N0, le prix vient du produit ; à partir de N1 il viendra du module pricing, qui portera
    cette exception (docs/interfaces.md, section 5.5).
    """

    code = "PRICE_NOT_FOUND"
    status = 409
    title = "Prix introuvable"


class CartEmailRequired(InvalidRequest):
    """Validation d'un panier sans e-mail : la confirmation de commande n'aurait pas de
    destinataire. Erreur de validation sur le champ ``email`` (``VALIDATION_ERROR``)."""

    def __init__(self) -> None:
        super().__init__("Renseignez l'e-mail du panier avant de le valider.", field="email")


class QuantityLimitExceeded(InvalidRequest):
    """La quantité d'une ligne dépasserait la limite."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail, field="quantity")


@dataclass(frozen=True, slots=True)
class CartLine:
    """Une ligne : un produit, sa quantité, et le prix unitaire figé au moment de l'ajout."""

    id: CartLineId
    product_id: ProductId
    product_title: str
    quantity: int
    unit_price: Money

    def __post_init__(self) -> None:
        if not 1 <= self.quantity <= MAX_QUANTITY:
            raise QuantityLimitExceeded(f"La quantité doit être entre 1 et {MAX_QUANTITY}.")
        if self.unit_price.amount < 0:
            raise ValueError("prix unitaire négatif")

    @property
    def total(self) -> Money:
        return self.unit_price * self.quantity


@dataclass(slots=True)
class Cart:
    id: CartId
    currency: str
    created_at: datetime
    status: CartStatus = CartStatus.ACTIVE
    lines: list[CartLine] = field(default_factory=list)
    order_id: uuid.UUID | None = None
    """Commande créée à la validation. UUID brut : le panier ne dépend pas du module order."""
    email: str | None = None
    """Destinataire de la confirmation. En N0, l'e-mail seul ; les adresses arrivent en N2."""

    @classmethod
    def new(cls, currency: str, now: datetime) -> Cart:
        Money.zero(currency)  # refuse une devise inconnue
        return cls(id=CartId.new(), currency=currency, created_at=now)

    @property
    def subtotal(self) -> Money:
        return sum_money((line.total for line in self.lines), self.currency)

    def add(self, product_id: ProductId, title: str, unit_price: Money, quantity: int) -> CartLine:
        """Ajoute un produit. Le même produit déjà présent voit sa quantité augmenter, au prix
        figé lors du premier ajout."""
        self._ensure_active()
        if unit_price.currency != self.currency:
            raise PriceNotFound(
                f"Ce produit n'a pas de prix en {self.currency}, la devise du panier."
            )
        for index, line in enumerate(self.lines):
            if line.product_id == product_id:
                total = line.quantity + quantity
                if total > MAX_QUANTITY:
                    raise QuantityLimitExceeded(
                        f"La ligne contiendrait {total} unités : {MAX_QUANTITY} au maximum."
                    )
                merged = CartLine(line.id, product_id, line.product_title, total, line.unit_price)
                self.lines[index] = merged
                return merged
        line = CartLine(CartLineId.new(), product_id, title, quantity, unit_price)
        self.lines.append(line)
        return line

    def set_email(self, email: str) -> None:
        """Enregistre l'e-mail de l'acheteur (format déjà vérifié par l'API)."""
        self._ensure_active()
        self.email = email.strip()

    def ensure_ready_for_checkout(self) -> None:
        self._ensure_active()
        if not self.lines:
            raise CartEmpty("Le panier est vide : ajoutez un produit avant de valider.")
        if not self.email:
            raise CartEmailRequired

    def mark_completed(self, order_id: EntityId) -> None:
        self.ensure_ready_for_checkout()
        self.status = CartStatus.COMPLETED
        self.order_id = order_id.value

    def _ensure_active(self) -> None:
        if self.status is not CartStatus.ACTIVE:
            raise CartNotActive(f"Le panier {self.id} est {self.status.value} : il est figé.")
