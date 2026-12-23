from dataclasses import replace
from datetime import datetime

import pytest

from commercehub.modules.catalog.domain.product import InvalidProduct, ProductStatus
from commercehub.shared.money import Money
from tests.catalog.fakes import make_product


def test_un_produit_valide_se_construit() -> None:
    produit = make_product()

    assert produit.is_published
    assert produit.price == Money(2990, "EUR")


@pytest.mark.parametrize("statut", [ProductStatus.DRAFT, ProductStatus.ARCHIVED])
def test_seul_un_produit_publie_est_visible(statut: ProductStatus) -> None:
    assert not make_product(status=statut).is_published


@pytest.mark.parametrize("titre", ["", "   ", "x" * 201])
def test_titre_invalide(titre: str) -> None:
    with pytest.raises(InvalidProduct):
        make_product(title=titre)


@pytest.mark.parametrize(
    "slug", ["", "T-shirt", "t shirt", "t--shirt", "-tshirt", "tshirt-", "é", "a" * 121]
)
def test_slug_invalide(slug: str) -> None:
    with pytest.raises(InvalidProduct):
        make_product(slug=slug)


def test_un_prix_negatif_est_refuse() -> None:
    with pytest.raises(InvalidProduct, match="négatif"):
        make_product(amount=-1)


def test_un_prix_nul_est_accepte() -> None:
    assert make_product(amount=0).price.is_zero()


def test_la_date_de_creation_doit_avoir_un_fuseau() -> None:
    with pytest.raises(InvalidProduct, match="fuseau"):
        replace(make_product(), created_at=datetime(2026, 12, 20, 10, 0))
