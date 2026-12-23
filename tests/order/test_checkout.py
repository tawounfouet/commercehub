import pytest
from hypothesis import given
from hypothesis import strategies as st

from commercehub.modules.cart.application.carts import add_line, create_cart, set_email
from commercehub.modules.cart.domain.cart import CartStatus
from commercehub.modules.cart.public import CartEmpty, CartId, CartNotActive, CartNotFound
from commercehub.modules.catalog.public import ProductNotSellable
from commercehub.modules.order.application.checkout import IdempotencyKeyReused, place_order
from commercehub.modules.order.domain.order import Order, OrderStatus
from commercehub.modules.payment.public import PaymentProviderUnavailable, PaymentStatus
from commercehub.shared.money import Money
from tests.fakes import (
    FakeCartUnitOfWork,
    FakeCatalog,
    FakeCheckoutUnitOfWork,
    FakeStripe,
    Store,
    product_view,
)


def panier_rempli(store: Store, catalogue: FakeCatalog, quantite: int = 2) -> CartId:
    produit = next(iter(catalogue.products.values()))
    cart = create_cart(FakeCartUnitOfWork(store))
    add_line(FakeCartUnitOfWork(store), catalogue, cart.id, produit.product_id, quantite)
    set_email(FakeCartUnitOfWork(store), cart.id, "client@example.com")
    return cart.id


def test_la_validation_cree_la_commande_et_fige_le_panier() -> None:
    store, produit = Store(), product_view(2990)
    cart_id = panier_rempli(store, FakeCatalog(produit))

    commande = place_order(FakeCheckoutUnitOfWork(store), cart_id, "cle-1").order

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

    assert place_order(FakeCheckoutUnitOfWork(store), cart_id, "cle-1").order.total == Money(
        2990, "EUR"
    )


def test_un_panier_ne_se_valide_qu_une_fois() -> None:
    store = Store()
    cart_id = panier_rempli(store, FakeCatalog(product_view()))
    place_order(FakeCheckoutUnitOfWork(store), cart_id, "cle-1")

    with pytest.raises(CartNotActive):  # une autre clé : une nouvelle validation, refusée
        place_order(FakeCheckoutUnitOfWork(store), cart_id, "cle-2")
    assert len(store.orders) == 1


def test_un_panier_vide_ne_cree_pas_de_commande() -> None:
    store = Store()
    cart = create_cart(FakeCartUnitOfWork(store))

    with pytest.raises(CartEmpty):
        place_order(FakeCheckoutUnitOfWork(store), cart.id, "cle-1")
    assert store.orders == {}
    assert store.carts[cart.id].status is CartStatus.ACTIVE


def test_panier_inconnu() -> None:
    with pytest.raises(CartNotFound):
        place_order(FakeCheckoutUnitOfWork(Store()), CartId.new(), "cle-1")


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
        place_order(UnitOfWorkEnPanne(store), cart_id, "cle-1")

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

    commande = place_order(FakeCheckoutUnitOfWork(store), cart_id, "cle-1").order
    assert commande.total == Money(prix * quantite, "EUR")


# --- Paiement et idempotence ---------------------------------------------------------------


def test_la_validation_cree_un_paiement_en_attente_et_renvoie_le_client_secret() -> None:
    store, stripe = Store(), FakeStripe()
    cart_id = panier_rempli(store, FakeCatalog(product_view(2990)))

    validation = place_order(FakeCheckoutUnitOfWork(store, stripe), cart_id, "cle-1")

    assert validation.payment.client_secret == "pi_0001_secret_test"
    assert validation.payment.amount == validation.order.total
    (paiement,) = store.payments.values()
    assert paiement.status is PaymentStatus.PENDING
    assert paiement.order_id == validation.order.id.value
    assert validation.order.status is OrderStatus.PENDING_PAYMENT


def test_la_meme_cle_rejoue_la_meme_commande_sans_nouvel_effet() -> None:
    store, stripe = Store(), FakeStripe()
    cart_id = panier_rempli(store, FakeCatalog(product_view()))
    premiere = place_order(FakeCheckoutUnitOfWork(store, stripe), cart_id, "cle-1")

    rejouee = place_order(FakeCheckoutUnitOfWork(store, stripe), cart_id, "cle-1")

    assert rejouee.replayed
    assert rejouee.order == premiere.order
    assert rejouee.payment.client_secret == premiere.payment.client_secret
    assert (len(store.orders), len(store.payments), len(stripe.intents)) == (1, 1, 1)


def test_la_meme_cle_pour_un_autre_panier_est_refusee() -> None:
    store, catalogue = Store(), FakeCatalog(product_view())
    premier, second = panier_rempli(store, catalogue), panier_rempli(store, catalogue)
    place_order(FakeCheckoutUnitOfWork(store), premier, "cle-1")

    with pytest.raises(IdempotencyKeyReused):
        place_order(FakeCheckoutUnitOfWork(store), second, "cle-1")
    assert store.carts[second].status is CartStatus.ACTIVE


def test_stripe_indisponible_n_enregistre_rien() -> None:
    store, stripe = Store(), FakeStripe()
    cart_id = panier_rempli(store, FakeCatalog(product_view()))
    stripe.available = False

    with pytest.raises(PaymentProviderUnavailable):
        place_order(FakeCheckoutUnitOfWork(store, stripe), cart_id, "cle-1")

    assert (store.orders, store.payments, store.requests) == ({}, {}, {})
    assert store.carts[cart_id].status is CartStatus.ACTIVE
