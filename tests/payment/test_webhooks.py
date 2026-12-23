"""L'invariant de l'issue #9 : une commande n'est marquée payée qu'après confirmation de Stripe."""

from hypothesis import given
from hypothesis import strategies as st

from commercehub.modules.cart.application.carts import add_line, create_cart, set_email
from commercehub.modules.order.application.checkout import Checkout, place_order
from commercehub.modules.order.domain.order import OrderStatus
from commercehub.modules.order.public import OrderPaid
from commercehub.modules.payment.application.payments import (
    PaymentSucceeded,
    ProviderEvent,
    WebhookOutcome,
    handle_provider_event,
)
from commercehub.modules.payment.domain.payment import PaymentStatus
from tests.fakes import (
    FakeCartUnitOfWork,
    FakeCatalog,
    FakeCheckoutUnitOfWork,
    FakeMailer,
    FakeStripe,
    FakeWebhookUnitOfWork,
    Store,
    product_view,
    succeeded,
)


def commande_validee(store: Store, montant: int = 2990, quantite: int = 2) -> Checkout:
    catalogue = FakeCatalog(product_view(montant))
    produit = next(iter(catalogue.products))
    cart = create_cart(FakeCartUnitOfWork(store))
    add_line(FakeCartUnitOfWork(store), catalogue, cart.id, produit, quantite)
    set_email(FakeCartUnitOfWork(store), cart.id, "client@example.com")
    return place_order(FakeCheckoutUnitOfWork(store, FakeStripe()), cart.id, "cle-1")


def statut(store: Store, validation: Checkout) -> OrderStatus:
    return store.orders[validation.order.id].status


def test_la_commande_reste_en_attente_tant_que_stripe_n_a_rien_dit() -> None:
    store = Store()
    validation = commande_validee(store)

    assert statut(store, validation) is OrderStatus.PENDING_PAYMENT


def test_le_webhook_de_stripe_paie_la_commande() -> None:
    store = Store()
    validation = commande_validee(store)
    uow = FakeWebhookUnitOfWork(store)

    resultat = handle_provider_event(uow, succeeded("evt_1", "pi_0001", 5980))

    assert resultat is WebhookOutcome.PROCESSED
    assert statut(store, validation) is OrderStatus.PAID
    assert store.payments["pi_0001"].status is PaymentStatus.CAPTURED
    paiement, commande = uow.published
    assert isinstance(paiement, PaymentSucceeded)
    assert paiement.order_id == validation.order.id.value
    assert isinstance(commande, OrderPaid)
    assert (commande.order_id, commande.number, commande.customer_email) == (
        validation.order.id,
        validation.order.number,
        "client@example.com",
    )
    assert commande.total == validation.order.total


# --- E-mail de confirmation (issue #10) ----------------------------------------------------


def test_la_confirmation_part_quand_la_commande_est_payee() -> None:
    store, facteur = Store(), FakeMailer()
    validation = commande_validee(store)

    handle_provider_event(
        FakeWebhookUnitOfWork(store, facteur), succeeded("evt_1", "pi_0001", 5980)
    )

    (message,) = facteur.sent
    assert message.to == "client@example.com"
    assert validation.order.number in message.subject
    assert "Total TTC : 59,80\u00a0€" in message.text


def test_pas_d_email_avant_la_confirmation_de_stripe() -> None:
    store, facteur = Store(), FakeMailer()
    commande_validee(store)

    handle_provider_event(
        FakeWebhookUnitOfWork(store, facteur),
        ProviderEvent("evt_1", "payment_intent.processing", "pi_0001", None),
    )

    assert facteur.sent == []


def test_un_webhook_rejoue_ne_renvoie_pas_l_email() -> None:
    store, facteur = Store(), FakeMailer()
    commande_validee(store)

    for evenement in ("evt_1", "evt_1", "evt_2"):
        handle_provider_event(
            FakeWebhookUnitOfWork(store, facteur), succeeded(evenement, "pi_0001", 5980)
        )

    assert len(facteur.sent) == 1


def test_une_panne_de_resend_ne_defait_pas_le_paiement() -> None:
    store, facteur = Store(), FakeMailer()
    validation = commande_validee(store)
    facteur.broken = True

    resultat = handle_provider_event(
        FakeWebhookUnitOfWork(store, facteur), succeeded("evt_1", "pi_0001", 5980)
    )

    assert resultat is WebhookOutcome.PROCESSED
    assert statut(store, validation) is OrderStatus.PAID
    assert facteur.sent == []


def test_un_webhook_recu_deux_fois_ne_change_rien() -> None:
    store = Store()
    commande_validee(store)
    handle_provider_event(FakeWebhookUnitOfWork(store), succeeded("evt_1", "pi_0001", 5980))
    avant = (dict(store.orders), dict(store.payments), store.commits)
    uow = FakeWebhookUnitOfWork(store)

    resultat = handle_provider_event(uow, succeeded("evt_1", "pi_0001", 5980))

    assert resultat is WebhookOutcome.DUPLICATE
    assert (dict(store.orders), dict(store.payments), store.commits) == avant
    assert uow.published == []


def test_un_autre_evenement_pour_la_meme_intention_ne_republie_rien() -> None:
    store = Store()
    commande_validee(store)
    handle_provider_event(FakeWebhookUnitOfWork(store), succeeded("evt_1", "pi_0001", 5980))
    uow = FakeWebhookUnitOfWork(store)

    resultat = handle_provider_event(uow, succeeded("evt_2", "pi_0001", 5980))

    assert resultat is WebhookOutcome.IGNORED
    assert uow.published == []


def test_un_evenement_non_gere_est_note_et_ignore() -> None:
    store = Store()
    validation = commande_validee(store)

    resultat = handle_provider_event(
        FakeWebhookUnitOfWork(store), ProviderEvent("evt_1", "customer.created")
    )

    assert resultat is WebhookOutcome.IGNORED
    assert "evt_1" in store.webhooks
    assert statut(store, validation) is OrderStatus.PENDING_PAYMENT


def test_une_intention_inconnue_est_ignoree() -> None:
    store = Store()
    validation = commande_validee(store)

    resultat = handle_provider_event(
        FakeWebhookUnitOfWork(store), succeeded("evt_1", "pi_inconnue", 5980)
    )

    assert resultat is WebhookOutcome.IGNORED
    assert statut(store, validation) is OrderStatus.PENDING_PAYMENT


EVENEMENTS = st.lists(
    st.sampled_from(
        [
            ("bonne", "payment_intent.succeeded"),
            ("autre", "payment_intent.succeeded"),
            ("bonne", "payment_intent.processing"),
            ("bonne", "payment_intent.payment_failed"),
            ("bonne", "customer.created"),
        ]
    ),
    max_size=8,
)


@given(evenements=EVENEMENTS, rejouer=st.booleans())
def test_propriete_payee_seulement_apres_confirmation_de_stripe(
    evenements: list[tuple[str, str]], rejouer: bool
) -> None:
    """Quelle que soit la suite d'événements reçus, et même rejoués, la commande est payée
    si et seulement si Stripe a confirmé le paiement de son intention."""
    store = Store()
    validation = commande_validee(store)
    recus = [
        ProviderEvent(
            f"evt_{i}",
            type_,
            validation.payment.provider_ref if cible == "bonne" else "pi_autre",
            validation.order.total,
        )
        for i, (cible, type_) in enumerate(evenements)
    ]
    for evenement in recus + (recus if rejouer else []):
        handle_provider_event(FakeWebhookUnitOfWork(store), evenement)

    confirme = ("bonne", "payment_intent.succeeded") in evenements
    assert (statut(store, validation) is OrderStatus.PAID) == confirme
