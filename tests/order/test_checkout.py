import pytest
from hypothesis import given
from hypothesis import strategies as st

from commercehub.modules.cart.application.carts import add_line, create_cart
from commercehub.modules.cart.domain.cart import CartStatus
from commercehub.modules.cart.public import CartEmpty, CartId, CartNotActive, CartNotFound
from commercehub.modules.catalog.public import ProductNotSellable
from commercehub.modules.order.application.checkout import place_order
from commercehub.modules.order.domain.order import Order, OrderStatus
from commercehub.shared.money import Money
from tests.fakes import (
    FakeCartUnitOfWork,
    FakeCatalog,
    FakeCheckoutUnitOfWork,
    Store,
    product_view,
)


def panier_rempli(store: Store, catalogue: FakeCatalog, quantite: int = 2) -> CartId:
    produit = next(iter(catalogue.products.values()))
    cart = create_cart(FakeCartUnitOfWork(store))
    add_line(FakeCartUnitOfWork(store), catalogue, cart.id, produit.product_id, quantite)
    return cart.id


def test_la_validation_cree_la_commande_et_fige_le_panier() -> None:
    store, produit = Store(), product_view(2990)
    cart_id = panier_rempli(store, FakeCatalog(produit))

    commande = place_order(FakeCheckoutUnitOfWork(store), cart_id)

    assert commande.status is OrderStatus.PENDING_PAYMENT
    assert commande.number == "CH-000001"
    assert commande.total == Money(5980, "EUR")
    (ligne,) = commande.lines
    assert (ligne.product_id, ligne.product_title, ligne.quantity, ligne.unit_price) == (
        produit.product_id,
        "T-shirt",
        2,
        Money(2990, "EUR"),
    )
    assert store.orders == {commande.id: commande}
    assert store.carts[cart_id].status is CartStatus.COMPLETED
    assert store.carts[cart_id].order_id == commande.id.value


def test_la_commande_garde_le_prix_du_panier() -> None:
    store, produit = Store(), product_view(2990)
    catalogue = FakeCatalog(produit)
    cart_id = panier_rempli(store, catalogue, quantite=1)
    catalogue.products[produit.product_id] = product_view(3500)  # le prix change ensuite

    assert place_order(FakeCheckoutUnitOfWork(store), cart_id).total == Money(2990, "EUR")


def test_un_panier_ne_se_valide_qu_une_fois() -> None:
    store = Store()
    cart_id = panier_rempli(store, FakeCatalog(product_view()))
    place_order(FakeCheckoutUnitOfWork(store), cart_id)

    with pytest.raises(CartNotActive):
        place_order(FakeCheckoutUnitOfWork(store), cart_id)
    assert len(store.orders) == 1


def test_un_panier_vide_ne_cree_pas_de_commande() -> None:
    store = Store()
    cart = create_cart(FakeCartUnitOfWork(store))

    with pytest.raises(CartEmpty):
        place_order(FakeCheckoutUnitOfWork(store), cart.id)
    assert store.orders == {}
    assert store.carts[cart.id].status is CartStatus.ACTIVE


def test_panier_inconnu() -> None:
    with pytest.raises(CartNotFound):
        place_order(FakeCheckoutUnitOfWork(Store()), CartId.new())


class Panne(Exception):
    pass


class UnitOfWorkEnPanne(FakeCheckoutUnitOfWork):
    """L'enregistrement de la commande échoue après le verrouillage du panier."""

    def _open(self, staged: Store) -> None:
        super()._open(staged)

        def add(order: Order) -> None:
            raise Panne

        self.orders.add = add  # type: ignore[method-assign]


def test_rien_n_est_enregistre_si_la_commande_echoue() -> None:
    store = Store()
    cart_id = panier_rempli(store, FakeCatalog(product_view()))

    with pytest.raises(Panne):
        place_order(UnitOfWorkEnPanne(store), cart_id)

    assert store.orders == {}
    assert store.carts[cart_id].status is CartStatus.ACTIVE


def test_un_produit_non_vendable_n_entre_pas_au_panier() -> None:
    store = Store()
    cart = create_cart(FakeCartUnitOfWork(store))

    with pytest.raises(ProductNotSellable):
        add_line(FakeCartUnitOfWork(store), FakeCatalog(), cart.id, product_view().product_id, 1)


@given(prix=st.integers(0, 10**7), quantite=st.integers(1, 999))
def test_propriete_n0_de_bout_en_bout(prix: int, quantite: int) -> None:
    """Panier, ligne, validation : le total de la commande vaut prix x quantité."""
    store = Store()
    cart_id = panier_rempli(store, FakeCatalog(product_view(prix)), quantite)

    assert place_order(FakeCheckoutUnitOfWork(store), cart_id).total == Money(
        prix * quantite, "EUR"
    )
