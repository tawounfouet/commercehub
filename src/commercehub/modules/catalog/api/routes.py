"""Routes de la vitrine pour le catalogue : ``/store/v1/products``.

Le repository est fourni par ``entrypoints`` (``build_router``) : la couche ``api`` ne dépend
pas de ``infrastructure`` (ADR 0001).
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from commercehub.modules.catalog.application.products import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    ProductRepository,
    get_published_product,
    list_published_products,
)
from commercehub.modules.catalog.domain.product import Product


class MoneyOut(BaseModel):
    """Montant en unités mineures et code de devise ISO 4217 (docs/interfaces.md, section 2.1)."""

    amount: int = Field(examples=[2990])
    currency: str = Field(pattern="^[A-Z]{3}$", examples=["EUR"])


class ProductOut(BaseModel):
    """Produit tel que la vitrine le voit."""

    id: str = Field(examples=["prod_01kcx5t7h0f8r3m2q9w4e6y1za"])
    title: str = Field(examples=["T-shirt coton bio"])
    slug: str = Field(examples=["t-shirt-coton-bio"])
    price: MoneyOut

    @classmethod
    def of(cls, product: Product) -> ProductOut:
        return cls(
            id=str(product.id),
            title=product.title,
            slug=product.slug,
            price=MoneyOut(amount=product.price.amount, currency=product.price.currency),
        )


class ProductList(BaseModel):
    """Une page de produits ; ``next_cursor`` vaut ``null`` à la dernière page."""

    items: list[ProductOut]
    next_cursor: str | None


def build_router(get_repository: Callable[[], ProductRepository]) -> APIRouter:
    """Routes du catalogue, avec la fonction qui fournit le repository à chaque requête."""
    router = APIRouter(prefix="/store/v1/products", tags=["store : catalogue"])
    Repository = Annotated[ProductRepository, Depends(get_repository)]  # noqa: N806

    @router.get("", summary="Liste des produits publiés")
    def list_products(
        repository: Repository,
        limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = DEFAULT_PAGE_SIZE,
        cursor: Annotated[str | None, Query(max_length=200)] = None,
    ) -> ProductList:
        page = list_published_products(repository, limit=limit, cursor=cursor)
        return ProductList(
            items=[ProductOut.of(product) for product in page.items],
            next_cursor=page.next_cursor,
        )

    @router.get(
        "/{id_or_slug}",
        summary="Fiche d'un produit publié, par identifiant ou par slug",
        responses={404: {"description": "Produit inconnu ou non publié (Problem Details)"}},
    )
    def get_product(id_or_slug: str, repository: Repository) -> ProductOut:
        return ProductOut.of(get_published_product(repository, id_or_slug))

    return router
