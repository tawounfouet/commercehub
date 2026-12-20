"""Le produit de N0 : un titre, un slug, un statut et un prix, sans variantes.

En N1, le produit gagnera ses variantes et le prix partira dans le module ``pricing``
(docs/modelisation.md). En N0, un seul prix par produit suffit à la tranche verticale.
"""

import re
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from commercehub.modules.catalog.domain.ids import ProductId
from commercehub.shared.errors import NotFound
from commercehub.shared.money import Money

SLUG_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
TITLE_MAX_LENGTH = 200
SLUG_MAX_LENGTH = 120


class ProductStatus(StrEnum):
    """Cycle de vie d'un produit (docs/modelisation.md). Seul ``published`` va en vitrine."""

    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class InvalidProduct(ValueError):
    """Produit qui viole un invariant (titre vide, slug mal formé, prix négatif)."""


class ProductNotFound(NotFound):
    """Produit inconnu, ou pas publié."""


@dataclass(frozen=True, slots=True)
class Product:
    """Un produit vendable. Les invariants sont vérifiés à la construction."""

    id: ProductId
    title: str
    slug: str
    status: ProductStatus
    price: Money
    created_at: datetime

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise InvalidProduct("le titre est vide")
        if len(self.title) > TITLE_MAX_LENGTH:
            raise InvalidProduct(f"le titre dépasse {TITLE_MAX_LENGTH} caractères")
        if len(self.slug) > SLUG_MAX_LENGTH or not SLUG_PATTERN.fullmatch(self.slug):
            raise InvalidProduct(
                f"slug invalide : {self.slug!r} (minuscules, chiffres et tirets simples)"
            )
        if self.price.amount < 0:
            raise InvalidProduct("le prix est négatif")
        if self.created_at.tzinfo is None:
            raise InvalidProduct("la date de création doit avoir un fuseau horaire")

    @property
    def is_published(self) -> bool:
        return self.status is ProductStatus.PUBLISHED
