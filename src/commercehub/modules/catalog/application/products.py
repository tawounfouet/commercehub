"""Lecture du catalogue pour la vitrine : fiche produit et liste paginée.

Les services dépendent d'un ``ProductRepository`` (un protocole) : l'implémentation SQL est
dans ``infrastructure``, une implémentation en mémoire sert aux tests.
"""

import base64
import binascii
import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from commercehub.modules.catalog.domain.ids import ProductId
from commercehub.modules.catalog.domain.product import Product, ProductNotFound
from commercehub.shared.errors import InvalidRequest
from commercehub.shared.ids import InvalidId

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


class ProductRepository(Protocol):
    """Accès en lecture aux produits."""

    def get(self, product_id: ProductId) -> Product | None:
        """Le produit, quel que soit son statut, ou ``None``."""
        ...

    def get_by_slug(self, slug: str) -> Product | None:
        """Le produit de ce slug, quel que soit son statut, ou ``None``."""
        ...

    def list_published(self, *, limit: int, after: ProductId | None) -> Sequence[Product]:
        """Au plus ``limit`` produits publiés, dans l'ordre de création, après ``after``."""
        ...


@dataclass(frozen=True, slots=True)
class ProductPage:
    """Une page de la liste, avec le curseur de la page suivante (``None`` à la fin)."""

    items: Sequence[Product]
    next_cursor: str | None


def get_published_product(repository: ProductRepository, id_or_slug: str) -> Product:
    """Fiche produit pour la vitrine, par identifiant (``prod_...``) ou par slug.

    Un brouillon ou un produit archivé est traité comme inconnu : la vitrine ne doit pas
    pouvoir deviner qu'il existe.
    """
    product: Product | None
    if id_or_slug.startswith(f"{ProductId.PREFIX}_"):
        try:
            product = repository.get(ProductId.parse(id_or_slug))
        except InvalidId:
            product = None
    else:
        product = repository.get_by_slug(id_or_slug)
    if product is None or not product.is_published:
        raise ProductNotFound(f"Aucun produit publié ne correspond à « {id_or_slug} ».")
    return product


def list_published_products(
    repository: ProductRepository, *, limit: int = DEFAULT_PAGE_SIZE, cursor: str | None = None
) -> ProductPage:
    """Produits publiés, pagination par curseur (docs/interfaces.md, section 2.2)."""
    if not 1 <= limit <= MAX_PAGE_SIZE:
        raise InvalidRequest(f"limit doit être entre 1 et {MAX_PAGE_SIZE}", field="limit")
    after = decode_cursor(cursor) if cursor else None
    # Un élément de plus que demandé indique s'il existe une page suivante.
    rows = list(repository.list_published(limit=limit + 1, after=after))
    items, has_more = rows[:limit], len(rows) > limit
    return ProductPage(items=items, next_cursor=encode_cursor(items[-1].id) if has_more else None)


def encode_cursor(last_id: ProductId) -> str:
    """Curseur opaque : le dernier identifiant de la page, en JSON puis base64url."""
    payload = json.dumps({"id": str(last_id)}, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(payload).rstrip(b"=").decode()


def decode_cursor(cursor: str) -> ProductId:
    """Inverse de :func:`encode_cursor`. Un curseur illisible est une erreur de validation."""
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode()))
        return ProductId.parse(payload["id"])
    except (binascii.Error, ValueError, KeyError, TypeError, UnicodeDecodeError) as error:
        raise InvalidRequest("curseur de pagination illisible", field="cursor") from error
