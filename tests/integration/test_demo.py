from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from commercehub.entrypoints.api import create_app
from commercehub.entrypoints.demo import Level, database_checks, describe_order
from commercehub.modules.catalog.infrastructure.demo import seed_demo_catalog
from tests.fakes import FakeMailer
from tests.integration.stripe_de_test import StripeDeTest, evenement_stripe, signer

RACINE = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.integration


def vider(engine: Engine) -> None:
    with engine.begin() as connexion:
        connexion.execute(
            text(
                'truncate cart.cart, "order"."order", "order".checkout_request, catalog.product, '
                "payment.payment, payment.processed_webhook cascade"
            )
        )


@pytest.fixture
def base(engine: Engine) -> Iterator[Engine]:
    command.upgrade(Config(str(RACINE / "alembic.ini")), "head")
    vider(engine)
    yield engine
    vider(engine)


def test_la_base_est_prete_une_fois_le_catalogue_insere(base: Engine) -> None:
    with base.connect() as connexion:
        avant = {c.subject: c.level for c in database_checks(connexion)}
    with base.begin() as connexion:
        seed_demo_catalog(connexion)
    with base.connect() as connexion:
        apres = {c.subject: c.level for c in database_checks(connexion)}

    assert avant == {"Base": Level.OK, "Catalogue": Level.FAILURE}
    assert apres == {"Base": Level.OK, "Catalogue": Level.OK}


def test_l_etat_d_une_commande_payee(base: Engine) -> None:
    with base.begin() as connexion:
        seed_demo_catalog(connexion)
    client = TestClient(
        create_app(base, payment_provider=StripeDeTest(), email_sender=FakeMailer())
    )
    panier = client.post("/store/v1/carts").json()["id"]
    produit = client.get("/store/v1/products/t-shirt-coton-bio").json()["id"]
    client.post(f"/store/v1/carts/{panier}/lines", json={"product_id": produit, "quantity": 2})
    client.patch(f"/store/v1/carts/{panier}", json={"email": "client@example.com"})
    numero = client.post(
        f"/store/v1/carts/{panier}/complete", headers={"Idempotency-Key": "demo"}
    ).json()["order"]["number"]
    payload = evenement_stripe("evt_demo", "pi_0001", 5980)
    client.post("/webhooks/stripe", content=payload, headers={"Stripe-Signature": signer(payload)})

    with base.connect() as connexion:
        description = describe_order(connexion, numero)
        inconnue = describe_order(connexion, "CH-999999")

    assert description is not None
    assert description.splitlines()[0] == f"Commande {numero} : paid"
    for attendu in (
        "e-mail client@example.com",
        "- T-shirt coton bio x 2 : 59,80\u00a0€",
        "Total TTC : 59,80\u00a0€",
        "Paiement : captured, 59,80\u00a0€ encaissé (Stripe pi_0001)",
        "Dernier webhook reçu : payment_intent.succeeded (evt_demo)",
    ):
        assert attendu in description
    assert inconnue is None
