"""Repository en mémoire, pour tester les services et les routes sans PostgreSQL."""

from collections.abc import Sequence
from datetime import UTC, datetime

from commercehub.modules.catalog.domain.ids import ProductId
from commercehub.modules.catalog.domain.product import Product, ProductStatus
from commercehub.shared.money import Money


def make_product(
    *,
    title: str = "T-shirt coton bio",
    slug: str = "t-shirt-coton-bio",
    status: ProductStatus = ProductStatus.PUBLISHED,
    amount: int = 2990,
    currency: str = "EUR",
) -> Product:
    return Product(
        id=ProductId.new(),
        title=title,
        slug=slug,
        status=status,
        price=Money(amount, currency),
        created_at=datetime(2026, 12, 20, 10, 0, tzinfo=UTC),
    )


class InMemoryProductRepository:
    def __init__(self, products: Sequence[Product] = ()) -> None:
        self.products = {product.id: product for product in products}

    def get(self, product_id: ProductId) -> Product | None:
        return self.products.get(product_id)

    def get_by_slug(self, slug: str) -> Product | None:
        return next((p for p in self.products.values() if p.slug == slug), None)

    def list_published(self, *, limit: int, after: ProductId | None) -> Sequence[Product]:
        published = sorted(
            (p for p in self.products.values() if p.is_published), key=lambda p: p.id.value
        )
        if after is not None:
            published = [p for p in published if p.id.value > after.value]
        return published[:limit]
