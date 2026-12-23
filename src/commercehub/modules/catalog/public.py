"""Interface publique du module catalog.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie). Les autres
modules reçoivent des DTO immuables (``ProductView``), jamais l'entité ``Product``.
"""

from dataclasses import dataclass

from commercehub.modules.catalog.application.products import ProductRepository
from commercehub.modules.catalog.domain.ids import ProductId, VariantId
from commercehub.modules.catalog.domain.product import (
    Product,
    ProductNotFound,
    ProductNotSellable,
)
from commercehub.shared.money import Money


@dataclass(frozen=True, slots=True)
class ProductView:
    """Ce qu'un autre module sait d'un produit : de quoi l'afficher et le facturer."""

    product_id: ProductId
    title: str
    price: Money
    is_published: bool

    @classmethod
    def of(cls, product: Product) -> ProductView:
        return cls(product.id, product.title, product.price, product.is_published)


class CatalogService:
    """Service du catalogue pour les autres modules (docs/interfaces.md, section 5.2)."""

    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    def get_sellable(self, product_id: ProductId) -> ProductView:
        """Le produit, s'il est publié ; sinon ``ProductNotSellable``."""
        product = self._repository.get(product_id)
        if product is None or not product.is_published:
            raise ProductNotSellable(f"Le produit {product_id} n'est pas en vente.")
        return ProductView.of(product)


__all__ = [
    "CatalogService",
    "ProductId",
    "ProductNotFound",
    "ProductNotSellable",
    "ProductView",
    "VariantId",
]
