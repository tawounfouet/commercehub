"""Repository SQL des produits (PostgreSQL, SQLAlchemy Core)."""

from collections.abc import Callable, Sequence

import sqlalchemy as sa
from sqlalchemy import Engine

from commercehub.modules.catalog.domain.ids import ProductId
from commercehub.modules.catalog.domain.product import Product, ProductStatus
from commercehub.modules.catalog.infrastructure.tables import product as product_table
from commercehub.shared.money import Money


class SqlProductRepository:
    """Implémente ``ProductRepository``. Chaque lecture ouvre sa propre connexion."""

    def __init__(self, engine: Engine | Callable[[], Engine]) -> None:
        # Un moteur, ou une fonction qui le crée au premier usage : l'application démarre
        # sans base (GET /health), la connexion n'est demandée qu'à la première lecture.
        self._engine = engine

    def _connect(self) -> sa.Connection:
        engine = self._engine if isinstance(self._engine, Engine) else self._engine()
        return engine.connect()

    def get(self, product_id: ProductId) -> Product | None:
        return self._one(product_table.c.id == product_id.value)

    def get_by_slug(self, slug: str) -> Product | None:
        return self._one(product_table.c.slug == slug)

    def list_published(self, *, limit: int, after: ProductId | None) -> Sequence[Product]:
        query = (
            sa.select(product_table)
            .where(product_table.c.status == ProductStatus.PUBLISHED.value)
            .order_by(product_table.c.id)
            .limit(limit)
        )
        if after is not None:
            query = query.where(product_table.c.id > after.value)
        with self._connect() as connection:
            return [to_product(row) for row in connection.execute(query).mappings()]

    def _one(self, condition: sa.ColumnElement[bool]) -> Product | None:
        with self._connect() as connection:
            row = connection.execute(sa.select(product_table).where(condition)).mappings().first()
        return to_product(row) if row else None


def to_product(row: sa.RowMapping) -> Product:
    """Ligne SQL vers entité du domaine ; les invariants sont revérifiés à la construction."""
    return Product(
        id=ProductId(row["id"]),
        title=row["title"],
        slug=row["slug"],
        status=ProductStatus(row["status"]),
        price=Money(row["price_amount"], row["price_currency"].strip()),
        created_at=row["created_at"],
    )
