from datetime import UTC, datetime

import pytest
from hypothesis import given
from hypothesis import strategies as st

from commercehub.modules.cart.domain.cart import (
    MAX_QUANTITY,
    Cart,
    CartEmailRequired,
    CartEmpty,
    CartNotActive,
    CartStatus,
    PriceNotFound,
    QuantityLimitExceeded,
)
from commercehub.modules.catalog.public import ProductId
from commercehub.modules.order.public import OrderId
from commercehub.shared.money import Money, UnknownCurrency

MAINTENANT = datetime(2026, 12, 23, 9, 0, tzinfo=UTC)


def panier(devise: str = "EUR") -> Cart:
    return Cart.new(devise, MAINTENANT)


def test_un_nouveau_panier_est_actif_et_vide() -> None:
    nouveau = panier()

    assert nouveau.status is CartStatus.ACTIVE
    assert nouveau.lines == []
    assert nouveau.subtotal == Money(0, "EUR")


def test_une_devise_inconnue_est_refusee() -> None:
    with pytest.raises(UnknownCurrency):
        panier("ZZZ")


def test_ajouter_un_produit() -> None:
    nouveau = panier()

    ligne = nouveau.add(ProductId.new(), "T-shirt", Money(2990, "EUR"), 2)

    assert ligne.total == Money(5980, "EUR")
    assert nouveau.subtotal == Money(5980, "EUR")


def test_le_meme_produit_cumule_la_quantite_au_premier_prix() -> None:
    nouveau, produit = panier(), ProductId.new()
    premiere = nouveau.add(produit, "T-shirt", Money(2990, "EUR"), 2)

    cumulee = nouveau.add(produit, "T-shirt", Money(3500, "EUR"), 1)

    assert len(nouveau.lines) == 1
    assert cumulee.id == premiere.id
    assert cumulee.quantity == 3
    assert cumulee.unit_price == Money(2990, "EUR")  # prix figé au premier ajout


def test_un_prix_dans_une_autre_devise_est_refuse() -> None:
    with pytest.raises(PriceNotFound):
        panier("USD").add(ProductId.new(), "T-shirt", Money(2990, "EUR"), 1)


@pytest.mark.parametrize("quantite", [0, -1, MAX_QUANTITY + 1])
def test_quantite_hors_bornes(quantite: int) -> None:
    with pytest.raises(QuantityLimitExceeded):
        panier().add(ProductId.new(), "T-shirt", Money(2990, "EUR"), quantite)


def test_le_cumul_ne_depasse_pas_la_limite() -> None:
    nouveau, produit = panier(), ProductId.new()
    nouveau.add(produit, "T-shirt", Money(2990, "EUR"), MAX_QUANTITY)

    with pytest.raises(QuantityLimitExceeded) as erreur:
        nouveau.add(produit, "T-shirt", Money(2990, "EUR"), 1)

    assert erreur.value.field == "quantity"
    assert nouveau.lines[0].quantity == MAX_QUANTITY


def test_un_panier_vide_ne_se_valide_pas() -> None:
    with pytest.raises(CartEmpty):
        panier().mark_completed(OrderId.new())


def test_un_panier_sans_email_ne_se_valide_pas() -> None:
    nouveau = panier()
    nouveau.add(ProductId.new(), "T-shirt", Money(2990, "EUR"), 1)

    with pytest.raises(CartEmailRequired) as erreur:
        nouveau.mark_completed(OrderId.new())

    assert erreur.value.field == "email"
    assert nouveau.status is CartStatus.ACTIVE


def test_l_email_est_enregistre_sans_espaces() -> None:
    nouveau = panier()

    nouveau.set_email("  client@example.com ")

    assert nouveau.email == "client@example.com"


def test_un_panier_valide_est_fige() -> None:
    nouveau = panier()
    nouveau.add(ProductId.new(), "T-shirt", Money(2990, "EUR"), 1)
    nouveau.set_email("client@example.com")
    commande = OrderId.new()

    nouveau.mark_completed(commande)

    assert nouveau.status is CartStatus.COMPLETED
    assert nouveau.order_id == commande.value
    with pytest.raises(CartNotActive):
        nouveau.add(ProductId.new(), "Tasse", Money(1450, "EUR"), 1)
    with pytest.raises(CartNotActive):
        nouveau.set_email("autre@example.com")
    with pytest.raises(CartNotActive):
        nouveau.mark_completed(OrderId.new())


@given(
    st.lists(st.tuples(st.integers(0, 10**7), st.integers(1, MAX_QUANTITY)), min_size=1, max_size=8)
)
def test_propriete_le_sous_total_est_la_somme_prix_fois_quantite(
    lignes: list[tuple[int, int]],
) -> None:
    nouveau = panier()
    for prix, quantite in lignes:
        nouveau.add(ProductId.new(), "Produit", Money(prix, "EUR"), quantite)

    assert nouveau.subtotal == Money(sum(p * q for p, q in lignes), "EUR")
