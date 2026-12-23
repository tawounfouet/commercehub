import uuid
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
from commercehub.modules.cart.infrastructure import tables as cart_tables
from commercehub.modules.catalog.infrastructure.demo import seed_demo_catalog
from commercehub.modules.order.infrastructure import tables as order_tables
from tests.integration.stripe_de_test import StripeDeTest

RACINE = Path(__file__).resolve().parents[2]
PANIERS = "/store/v1/carts"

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
def client(base: Engine) -> TestClient:
    return TestClient(create_app(base, payment_provider=StripeDeTest()))


def valider(client: TestClient, panier: str, cle: str | None = None) -> Any:
    client.patch(f"{PANIERS}/{panier}", json={"email": "client@example.com"})
    return client.post(
        f"{PANIERS}/{panier}/complete", headers={"Idempotency-Key": cle or str(uuid.uuid4())}
    )


def produit(client: TestClient, slug: str = "t-shirt-coton-bio") -> dict[str, Any]:
    reponse: dict[str, Any] = client.get(f"/store/v1/products/{slug}").json()
    return reponse


def nouveau_panier(client: TestClient, devise: str = "EUR") -> str:
    reponse = client.post(PANIERS, json={"currency": devise})
    assert reponse.status_code == 201
    identifiant: str = reponse.json()["id"]
    return identifiant


def ajouter(client: TestClient, panier: str, produit_id: str, quantite: int) -> Any:
    return client.post(
        f"{PANIERS}/{panier}/lines", json={"product_id": produit_id, "quantity": quantite}
    )


def test_parcours_complet(client: TestClient, base: Engine) -> None:
    tshirt = produit(client)

    creation = client.post(PANIERS)
    panier = creation.json()["id"]
    assert creation.headers["location"] == f"{PANIERS}/{panier}"
    assert creation.json()["status"] == "active"

    ajout = ajouter(client, panier, tshirt["id"], 2)
    assert ajout.status_code == 201
    assert ajout.headers["location"].startswith(f"{PANIERS}/{panier}/lines/cli_")
    ajouter(client, panier, tshirt["id"], 1)

    email = client.patch(f"{PANIERS}/{panier}", json={"email": "client@example.com"})
    assert (email.status_code, email.json()["email"]) == (200, "client@example.com")

    lu = client.get(f"{PANIERS}/{panier}").json()
    (ligne,) = lu["lines"]
    assert ligne["quantity"] == 3
    assert ligne["title"] == "T-shirt coton bio"
    assert lu["totals"]["total"] == {"amount": 8970, "currency": "EUR"}

    validation = valider(client, panier)
    assert validation.status_code == 201
    commande = validation.json()["order"]
    assert commande["status"] == "pending_payment"
    assert commande["number"].startswith("CH-")
    assert commande["total"] == {"amount": 8970, "currency": "EUR"}
    assert client.get(f"{PANIERS}/{panier}").json()["status"] == "completed"

    with base.connect() as connexion:
        en_base = connexion.execute(
            text('select number, status, total, email from "order"."order"')
        ).one()
        lignes = connexion.execute(
            text('select product_title, quantity, unit_amount from "order".order_line')
        ).all()
    assert tuple(en_base) == (commande["number"], "pending_payment", 8970, "client@example.com")
    assert [tuple(ligne) for ligne in lignes] == [("T-shirt coton bio", 3, 2990)]


def test_la_commande_garde_le_prix_du_panier(client: TestClient, base: Engine) -> None:
    panier = nouveau_panier(client)
    ajouter(client, panier, produit(client)["id"], 2)
    with base.begin() as connexion:
        connexion.execute(text("update catalog.product set price_amount = 9900"))

    commande = valider(client, panier).json()["order"]

    assert commande["total"] == {"amount": 5980, "currency": "EUR"}


def test_un_panier_valide_est_fige(client: TestClient) -> None:
    panier = nouveau_panier(client)
    tshirt = produit(client)["id"]
    ajouter(client, panier, tshirt, 1)
    valider(client, panier)

    for reponse in (
        valider(client, panier),
        ajouter(client, panier, tshirt, 1),
    ):
        assert reponse.status_code == 409
        assert reponse.json()["code"] == "CART_NOT_ACTIVE"


def test_deux_validations_simultanees_ne_creent_qu_une_commande(
    client: TestClient, base: Engine
) -> None:
    panier = nouveau_panier(client)
    ajouter(client, panier, produit(client)["id"], 1)

    with ThreadPoolExecutor(max_workers=2) as executeur:
        reponses = list(executeur.map(lambda _: valider(client, panier), range(2)))

    assert sorted(r.status_code for r in reponses) == [201, 409]
    with base.connect() as connexion:
        assert connexion.execute(text('select count(*) from "order"."order"')).scalar_one() == 1


def test_les_numeros_de_commande_croissent(client: TestClient) -> None:
    numeros = []
    for _ in range(3):
        panier = nouveau_panier(client)
        ajouter(client, panier, produit(client)["id"], 1)
        numeros.append(valider(client, panier).json()["order"]["number"])

    assert numeros == sorted(numeros)
    assert len(set(numeros)) == 3


@pytest.mark.parametrize(
    ("cas", "statut", "code"),
    [
        ("panier vide", 409, "CART_EMPTY"),
        ("panier inconnu", 404, "NOT_FOUND"),
        ("produit inconnu", 409, "VARIANT_NOT_SELLABLE"),
        ("produit en brouillon", 409, "VARIANT_NOT_SELLABLE"),
        ("quantité trop grande", 422, "VALIDATION_ERROR"),
        ("cumul trop grand", 422, "VALIDATION_ERROR"),
        ("autre devise", 409, "PRICE_NOT_FOUND"),
        ("devise inconnue", 422, "VALIDATION_ERROR"),
        ("e-mail invalide", 422, "VALIDATION_ERROR"),
        ("validation sans e-mail", 422, "VALIDATION_ERROR"),
        ("e-mail d'un panier validé", 409, "CART_NOT_ACTIVE"),
    ],
)
def test_erreurs(client: TestClient, base: Engine, cas: str, statut: int, code: str) -> None:
    tshirt = produit(client)["id"]
    match cas:
        case "panier vide":
            reponse = valider(client, nouveau_panier(client))
        case "panier inconnu":
            reponse = client.get(f"{PANIERS}/cart_01jfk3n6q4cj2t4h8v0p7d9x5e")
        case "produit inconnu":
            reponse = ajouter(client, nouveau_panier(client), "prod_01jfk3n6q4cj2t4h8v0p7d9x5e", 1)
        case "produit en brouillon":
            with base.begin() as connexion:
                connexion.execute(text("update catalog.product set status = 'draft'"))
            reponse = ajouter(client, nouveau_panier(client), tshirt, 1)
        case "quantité trop grande":
            reponse = ajouter(client, nouveau_panier(client), tshirt, 1000)
        case "cumul trop grand":
            panier = nouveau_panier(client)
            ajouter(client, panier, tshirt, 999)
            reponse = ajouter(client, panier, tshirt, 1)
        case "autre devise":
            reponse = ajouter(client, nouveau_panier(client, "USD"), tshirt, 1)
        case "devise inconnue":
            reponse = client.post(PANIERS, json={"currency": "ZZZ"})
        case "e-mail invalide":
            reponse = client.patch(
                f"{PANIERS}/{nouveau_panier(client)}", json={"email": "pas-un-email"}
            )
            assert reponse.json()["errors"][0]["field"] == "email"
        case "validation sans e-mail":
            panier = nouveau_panier(client)
            ajouter(client, panier, tshirt, 1)
            reponse = client.post(
                f"{PANIERS}/{panier}/complete", headers={"Idempotency-Key": "sans-email"}
            )
            assert reponse.json()["errors"] == [
                {"field": "email", "message": "Renseignez l'e-mail du panier avant de le valider."}
            ]
        case "e-mail d'un panier validé":
            panier = nouveau_panier(client)
            ajouter(client, panier, tshirt, 1)
            valider(client, panier)
            reponse = client.patch(f"{PANIERS}/{panier}", json={"email": "autre@example.com"})

    assert (reponse.status_code, reponse.json()["code"]) == (statut, code)
    assert reponse.headers["content-type"] == "application/problem+json"


@pytest.mark.parametrize(
    ("schema", "table"),
    [
        ("cart", cart_tables.cart),
        ("cart", cart_tables.cart_line),
        ("order", order_tables.order),
        ("order", order_tables.order_line),
    ],
)
def test_les_tables_declarees_correspondent_aux_migrations(
    base: Engine, schema: str, table: sa.Table
) -> None:
    en_base = {c["name"]: c["nullable"] for c in inspect(base).get_columns(table.name, schema)}

    assert en_base == {c.name: c.nullable for c in table.columns}
