from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, inspect, text

from commercehub.entrypoints.api import create_app
from commercehub.modules.catalog.infrastructure.demo import seed_demo_catalog
from commercehub.modules.order.infrastructure import tables as order_tables
from commercehub.modules.payment.infrastructure import tables as payment_tables
from tests.fakes import FakeMailer
from tests.integration.stripe_de_test import StripeDeTest, evenement_stripe, signer

RACINE = Path(__file__).resolve().parents[2]
PANIERS = "/store/v1/carts"
WEBHOOK = "/webhooks/stripe"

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
    with engine.begin() as connexion:
        seed_demo_catalog(connexion)
    yield engine
    vider(engine)


@pytest.fixture
def stripe_de_test() -> StripeDeTest:
    return StripeDeTest()


@pytest.fixture
def facteur() -> FakeMailer:
    return FakeMailer()


@pytest.fixture
def client(base: Engine, stripe_de_test: StripeDeTest, facteur: FakeMailer) -> TestClient:
    return TestClient(create_app(base, payment_provider=stripe_de_test, email_sender=facteur))


def panier_rempli(client: TestClient, quantite: int = 2) -> str:
    panier: str = client.post(PANIERS).json()["id"]
    produit = client.get("/store/v1/products/t-shirt-coton-bio").json()["id"]
    client.post(f"{PANIERS}/{panier}/lines", json={"product_id": produit, "quantity": quantite})
    client.patch(f"{PANIERS}/{panier}", json={"email": "client@example.com"})
    return panier


def valider(client: TestClient, panier: str, cle: str = "cle-1") -> Any:
    return client.post(f"{PANIERS}/{panier}/complete", headers={"Idempotency-Key": cle})


def envoyer(client: TestClient, payload: str, signature: str | None = None) -> Any:
    entetes = {"Content-Type": "application/json"}
    entetes["Stripe-Signature"] = signature if signature is not None else signer(payload)
    return client.post(WEBHOOK, content=payload, headers=entetes)


def ligne(base: Engine, sql: str) -> tuple[Any, ...]:
    with base.connect() as connexion:
        return tuple(connexion.execute(text(sql)).one())


def test_la_validation_renvoie_le_client_secret_et_un_paiement_en_attente(
    client: TestClient, base: Engine
) -> None:
    reponse = valider(client, panier_rempli(client))

    assert reponse.status_code == 201
    corps = reponse.json()
    assert corps["payment"] == {"provider": "stripe", "client_secret": "pi_0001_secret_test"}
    assert corps["order"]["status"] == "pending_payment"
    assert ligne(base, "select status, amount, provider_ref from payment.payment") == (
        "pending",
        5980,
        "pi_0001",
    )


def test_la_cle_d_idempotence_est_obligatoire(client: TestClient) -> None:
    reponse = client.post(f"{PANIERS}/{panier_rempli(client)}/complete")

    assert reponse.status_code == 422
    assert reponse.json()["errors"][0]["field"] == "Idempotency-Key"


def test_la_meme_cle_rejoue_la_reponse(client: TestClient, base: Engine) -> None:
    panier = panier_rempli(client)
    premiere = valider(client, panier).json()

    rejouee = valider(client, panier)

    assert rejouee.status_code == 201
    assert rejouee.json() == premiere
    assert ligne(base, 'select count(*) from "order"."order"') == (1,)
    assert ligne(base, "select count(*) from payment.payment") == (1,)


def test_la_meme_cle_pour_un_autre_panier_est_refusee(client: TestClient) -> None:
    valider(client, panier_rempli(client))

    reponse = valider(client, panier_rempli(client))

    assert (reponse.status_code, reponse.json()["code"]) == (409, "IDEMPOTENCY_KEY_REUSED")


def test_la_commande_n_est_payee_qu_au_webhook_de_stripe(client: TestClient, base: Engine) -> None:
    valider(client, panier_rempli(client))
    assert ligne(base, 'select status from "order"."order"') == ("pending_payment",)

    reponse = envoyer(client, evenement_stripe("evt_1", "pi_0001", 5980))

    assert reponse.status_code == 200
    assert reponse.json() == {"received": True, "outcome": "processed"}
    assert ligne(base, 'select status from "order"."order"') == ("paid",)
    assert ligne(base, "select status, captured_amount from payment.payment") == ("captured", 5980)


def test_un_webhook_recu_deux_fois_ne_change_rien(client: TestClient, base: Engine) -> None:
    valider(client, panier_rempli(client))
    payload = evenement_stripe("evt_1", "pi_0001", 5980)
    envoyer(client, payload)

    reponse = envoyer(client, payload)

    assert reponse.json()["outcome"] == "duplicate"
    assert ligne(base, "select count(*) from payment.processed_webhook") == (1,)
    assert ligne(base, 'select status from "order"."order"') == ("paid",)


def test_deux_livraisons_simultanees_du_meme_webhook(client: TestClient, base: Engine) -> None:
    valider(client, panier_rempli(client))
    payload = evenement_stripe("evt_1", "pi_0001", 5980)

    with ThreadPoolExecutor(max_workers=2) as executeur:
        reponses = list(executeur.map(lambda _: envoyer(client, payload), range(2)))

    assert sorted(r.json()["outcome"] for r in reponses) == ["duplicate", "processed"]
    assert ligne(base, 'select status from "order"."order"') == ("paid",)


@pytest.mark.parametrize("cas", ["signature fausse", "corps modifié", "sans signature"])
def test_une_signature_invalide_est_refusee_sans_rien_traiter(
    client: TestClient, base: Engine, cas: str
) -> None:
    valider(client, panier_rempli(client))
    payload = evenement_stripe("evt_1", "pi_0001", 5980)
    match cas:
        case "signature fausse":
            reponse = envoyer(client, payload, signer(payload, "whsec_pirate"))
        case "corps modifié":
            reponse = envoyer(client, payload.replace("evt_1", "evt_2"), signer(payload))
        case "sans signature":
            reponse = client.post(WEBHOOK, content=payload)

    assert (reponse.status_code, reponse.json()["code"]) == (400, "INVALID_SIGNATURE")
    assert reponse.headers["content-type"] == "application/problem+json"
    assert ligne(base, 'select status from "order"."order"') == ("pending_payment",)
    assert ligne(base, "select count(*) from payment.processed_webhook") == (0,)


def test_un_evenement_non_gere_est_accepte_et_ignore(client: TestClient, base: Engine) -> None:
    valider(client, panier_rempli(client))

    reponse = envoyer(
        client, evenement_stripe("evt_1", "pi_0001", 5980, "payment_intent.processing")
    )

    assert reponse.json()["outcome"] == "ignored"
    assert ligne(base, 'select status from "order"."order"') == ("pending_payment",)


def test_l_email_de_confirmation_part_une_fois_au_paiement(
    client: TestClient, facteur: FakeMailer
) -> None:
    numero = valider(client, panier_rempli(client)).json()["order"]["number"]
    assert facteur.sent == []

    payload = evenement_stripe("evt_1", "pi_0001", 5980)
    envoyer(client, payload)
    envoyer(client, payload)

    (message,) = facteur.sent
    assert message.to == "client@example.com"
    assert message.subject == f"Commande {numero} confirmée"
    assert "T-shirt coton bio x 2" in message.text
    assert "Total TTC : 59,80\u00a0€" in message.text


def test_une_panne_d_envoi_ne_defait_pas_le_paiement(
    client: TestClient, base: Engine, facteur: FakeMailer
) -> None:
    valider(client, panier_rempli(client))
    facteur.broken = True

    reponse = envoyer(client, evenement_stripe("evt_1", "pi_0001", 5980))

    assert reponse.json()["outcome"] == "processed"
    assert ligne(base, 'select status from "order"."order"') == ("paid",)


@pytest.mark.parametrize(
    ("schema", "table"),
    [
        ("payment", payment_tables.payment),
        ("payment", payment_tables.processed_webhook),
        ("order", order_tables.checkout_request),
    ],
)
def test_les_tables_declarees_correspondent_aux_migrations(
    base: Engine, schema: str, table: sa.Table
) -> None:
    en_base = {c["name"]: c["nullable"] for c in inspect(base).get_columns(table.name, schema)}

    assert en_base == {c.name: c.nullable for c in table.columns}
