import pytest
from hypothesis import given
from hypothesis import strategies as st

from commercehub.modules.catalog.application.products import (
    MAX_PAGE_SIZE,
    decode_cursor,
    encode_cursor,
    get_published_product,
    list_published_products,
)
from commercehub.modules.catalog.domain.ids import ProductId
from commercehub.modules.catalog.domain.product import Product, ProductNotFound, ProductStatus
from commercehub.shared.errors import InvalidRequest
from tests.catalog.fakes import InMemoryProductRepository, make_product


def test_fiche_par_identifiant_et_par_slug() -> None:
    produit = make_product()
    depot = InMemoryProductRepository([produit])

    assert get_published_product(depot, str(produit.id)) == produit
    assert get_published_product(depot, "t-shirt-coton-bio") == produit


@pytest.mark.parametrize("statut", [ProductStatus.DRAFT, ProductStatus.ARCHIVED])
def test_un_produit_non_publie_est_introuvable(statut: ProductStatus) -> None:
    produit = make_product(status=statut)
    depot = InMemoryProductRepository([produit])

    with pytest.raises(ProductNotFound):
        get_published_product(depot, str(produit.id))
    with pytest.raises(ProductNotFound):
        get_published_product(depot, produit.slug)


@pytest.mark.parametrize(
    "inconnu", ["prod_01jfk3n6q4cj2t4h8v0p7d9x5e", "prod_pas-un-identifiant", "slug-inconnu"]
)
def test_identifiant_ou_slug_inconnu(inconnu: str) -> None:
    with pytest.raises(ProductNotFound):
        get_published_product(InMemoryProductRepository([make_product()]), inconnu)


def test_la_liste_ne_contient_que_les_produits_publies() -> None:
    publie = make_product(slug="publie")
    depot = InMemoryProductRepository(
        [publie, make_product(slug="brouillon", status=ProductStatus.DRAFT)]
    )

    page = list_published_products(depot)

    assert page.items == [publie]
    assert page.next_cursor is None


@given(
    nombre=st.integers(min_value=0, max_value=30),
    taille=st.integers(min_value=1, max_value=12),
)
def test_propriete_parcourir_les_pages_donne_chaque_produit_une_fois(
    nombre: int, taille: int
) -> None:
    produits = [make_product(slug=f"produit-{i}") for i in range(nombre)]
    depot = InMemoryProductRepository(produits)

    vus: list[Product] = []
    curseur: str | None = None
    pages = 0
    while True:
        page = list_published_products(depot, limit=taille, cursor=curseur)
        assert len(page.items) <= taille
        vus.extend(page.items)
        pages += 1
        curseur = page.next_cursor
        if curseur is None:
            break

    assert vus == produits  # ordre de création (UUID v7), sans doublon ni oubli
    assert pages == max(1, -(-nombre // taille))


def test_le_curseur_fait_l_aller_retour() -> None:
    identifiant = ProductId.new()

    assert decode_cursor(encode_cursor(identifiant)) == identifiant


@pytest.mark.parametrize(
    "curseur", ["!!!", "bm9uLWpzb24", "eyJhdXRyZSI6MX0", "eyJpZCI6Im9yZF8wMSJ9", "e30"]
)
def test_un_curseur_illisible_est_refuse(curseur: str) -> None:
    with pytest.raises(InvalidRequest) as erreur:
        list_published_products(InMemoryProductRepository(), cursor=curseur)

    assert erreur.value.field == "cursor"


@pytest.mark.parametrize("limite", [0, MAX_PAGE_SIZE + 1])
def test_limite_hors_bornes(limite: int) -> None:
    with pytest.raises(InvalidRequest):
        list_published_products(InMemoryProductRepository(), limit=limite)
