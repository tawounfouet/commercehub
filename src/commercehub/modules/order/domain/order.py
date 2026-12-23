"""La commande : une copie figée du panier au moment de la validation.

Les prix et les titres sont copiés : modifier le catalogue ensuite ne change pas une commande
passée. Les totaux sont vérifiés à la construction (docs/modelisation.md, section 8) :
``total = subtotal - discount_total + tax_total + shipping_total`` et ``subtotal`` est la
somme des lignes. En N0, remises, taxes et frais de port valent zéro.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum

from commercehub.modules.cart.public import CartId
from commercehub.modules.catalog.public import ProductId
from commercehub.modules.order.domain.ids import OrderId, OrderLineId
from commercehub.shared.errors import DomainError
from commercehub.shared.money import Money, sum_money

NUMBER_PATTERN = re.compile(r"CH-\d{6,}")


class OrderStatus(StrEnum):
    """Statuts de la commande (docs/modelisation.md, section 7.1). Transitions en N3."""

    DRAFT = "draft"
    PENDING_PAYMENT = "pending_payment"
    PAID = "paid"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    COMPLETED = "completed"
    CANCELED = "canceled"


class InvalidOrder(ValueError):
    """Commande incohérente : c'est un bug, pas une erreur du client."""


class InvalidTransition(DomainError):
    """Changement de statut interdit par la machine à états."""

    code = "INVALID_TRANSITION"
    status = 409
    title = "Changement de statut interdit"


def format_number(sequence_value: int) -> str:
    """Numéro lisible donné au client : ``CH-000123``."""
    return f"CH-{sequence_value:06d}"


@dataclass(frozen=True, slots=True)
class OrderLine:
    id: OrderLineId
    product_id: ProductId
    product_title: str
    quantity: int
    unit_price: Money

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise InvalidOrder("quantité nulle ou négative")
        if self.unit_price.amount < 0:
            raise InvalidOrder("prix unitaire négatif")

    @property
    def total(self) -> Money:
        return self.unit_price * self.quantity


@dataclass(frozen=True, slots=True)
class Order:
    id: OrderId
    number: str
    cart_id: CartId
    status: OrderStatus
    currency: str
    lines: tuple[OrderLine, ...]
    subtotal: Money
    discount_total: Money
    tax_total: Money
    shipping_total: Money
    total: Money
    placed_at: datetime
    email: str | None = None
    """Copie de l'e-mail du panier, destinataire de la confirmation."""

    def __post_init__(self) -> None:
        if not NUMBER_PATTERN.fullmatch(self.number):
            raise InvalidOrder(f"numéro mal formé : {self.number!r}")
        if not self.lines:
            raise InvalidOrder("une commande a au moins une ligne")
        if any(line.unit_price.currency != self.currency for line in self.lines):
            raise InvalidOrder("toutes les lignes sont dans la devise de la commande")
        if self.subtotal != sum_money((line.total for line in self.lines), self.currency):
            raise InvalidOrder("le sous-total n'est pas la somme des lignes")
        expected = self.subtotal - self.discount_total + self.tax_total + self.shipping_total
        if self.total != expected:
            raise InvalidOrder("total incohérent avec ses composantes")
        if self.placed_at.tzinfo is None:
            raise InvalidOrder("la date de commande doit avoir un fuseau horaire")

    @classmethod
    def place(
        cls,
        *,
        number: str,
        cart_id: CartId,
        currency: str,
        lines: Sequence[tuple[ProductId, str, int, Money]],
        placed_at: datetime,
        email: str | None = None,
    ) -> Order:
        """Nouvelle commande en attente de paiement, à partir de lignes (produit, titre,
        quantité, prix unitaire). Les totaux sont calculés ici, une seule fois."""
        order_lines = tuple(
            OrderLine(OrderLineId.new(), product_id, title, quantity, unit_price)
            for product_id, title, quantity, unit_price in lines
        )
        zero = Money.zero(currency)
        subtotal = sum_money((line.total for line in order_lines), currency)
        return cls(
            id=OrderId.new(),
            number=number,
            cart_id=cart_id,
            status=OrderStatus.PENDING_PAYMENT,
            currency=currency,
            lines=order_lines,
            subtotal=subtotal,
            discount_total=zero,
            tax_total=zero,
            shipping_total=zero,
            total=subtotal,
            placed_at=placed_at,
            email=email,
        )

    def mark_paid(self) -> Order:
        """La commande payée. Seule une commande en attente de paiement peut le devenir ; les
        autres transitions arrivent en N3 (docs/modelisation.md, section 7.1)."""
        if self.status is not OrderStatus.PENDING_PAYMENT:
            raise InvalidTransition(f"La commande {self.number} est {self.status.value}.")
        return replace(self, status=OrderStatus.PAID)
