from dataclasses import replace
from datetime import UTC, datetime

import pytest
from hypothesis import given
from hypothesis import strategies as st

from commercehub.modules.cart.public import CartId
from commercehub.modules.catalog.public import ProductId
from commercehub.modules.order.domain.order import InvalidOrder, Order, OrderStatus, format_number
from commercehub.shared.money import Money

MAINTENANT = datetime(2026, 12, 23, 9, 0, tzinfo=UTC)


def commande(*lignes: tuple[int, int], devise: str = "EUR") -> Order:
    return Order.place(
        number="CH-000001",
        cart_id=CartId.new(),
        currency=devise,
        lines=[(ProductId.new(), "Produit", q, Money(p, devise)) for p, q in lignes],
        placed_at=MAINTENANT,
    )


def test_une_commande_nait_en_attente_de_paiement() -> None:
    nouvelle = commande((2990, 2))

    assert nouvelle.status is OrderStatus.PENDING_PAYMENT
    assert nouvelle.subtotal == nouvelle.total == Money(5980, "EUR")
    assert nouvelle.discount_total == nouvelle.tax_total == nouvelle.shipping_total


@given(prix=st.integers(0, 10**9), quantite=st.integers(1, 999))
def test_propriete_n0_total_egal_prix_fois_quantite(prix: int, quantite: int) -> None:
    """L'invariant de N0 (feuille de route, section 5)."""
    assert commande((prix, quantite)).total == Money(prix * quantite, "EUR")


@given(st.lists(st.tuples(st.integers(0, 10**7), st.integers(1, 999)), min_size=1, max_size=10))
def test_propriete_total_egal_somme_des_lignes(lignes: list[tuple[int, int]]) -> None:
    nouvelle = commande(*lignes)

    assert nouvelle.total == Money(sum(p * q for p, q in lignes), "EUR")
    assert nouvelle.total == nouvelle.subtotal - nouvelle.discount_total + nouvelle.tax_total + (
        nouvelle.shipping_total
    )


def test_les_numeros_sont_lisibles() -> None:
    assert format_number(123) == "CH-000123"
    assert format_number(1_234_567) == "CH-1234567"


def test_une_commande_sans_ligne_est_refusee() -> None:
    with pytest.raises(InvalidOrder):
        commande()


def test_un_total_incoherent_est_refuse() -> None:
    with pytest.raises(InvalidOrder, match="total"):
        replace(commande((2990, 1)), total=Money(1, "EUR"))


def test_un_sous_total_incoherent_est_refuse() -> None:
    nouvelle = commande((2990, 1))

    with pytest.raises(InvalidOrder, match="sous-total"):
        replace(nouvelle, subtotal=Money(1, "EUR"), total=Money(1, "EUR"))


def test_un_numero_mal_forme_est_refuse() -> None:
    with pytest.raises(InvalidOrder, match="numéro"):
        replace(commande((2990, 1)), number="123")
