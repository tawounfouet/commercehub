from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError

from commercehub.entrypoints.api import create_app
from commercehub.modules.catalog.infrastructure.demo import DEMO_PRODUCTS, seed_demo_catalog
from commercehub.modules.catalog.infrastructure.tables import product as product_table

RACINE = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.integration


@pytest.fixture
def base(engine: Engine) -> Iterator[Engine]:
    """Base migrée, table des produits vide, données de démonstration insérées."""
    command.upgrade(Config(str(RACINE / "alembic.ini")), "head")
    with engine.begin() as connexion:
        connexion.execute(text("truncate catalog.product"))
        seed_demo_catalog(connexion)
    yield engine
    with engine.begin() as connexion:
        connexion.execute(text("truncate catalog.product"))


@pytest.fixture
def client(base: Engine) -> TestClient:
    return TestClient(create_app(base))


def test_le_produit_de_demonstration_est_servi_par_l_api(client: TestClient) -> None:
    liste = client.get("/store/v1/products").json()

    assert [p["slug"] for p in liste["items"]] == [d["slug"] for d in DEMO_PRODUCTS]
    assert liste["items"][0]["price"] == {"amount": 2990, "currency": "EUR"}

    fiche = client.get("/store/v1/products/t-shirt-coton-bio").json()
    assert client.get(f"/store/v1/products/{fiche['id']}").json() == fiche
    assert fiche["title"] == "T-shirt coton bio"


def test_pagination_sur_postgresql(client: TestClient) -> None:
    premiere = client.get("/store/v1/products", params={"limit": 1}).json()
    seconde = client.get(
        "/store/v1/products", params={"limit": 1, "cursor": premiere["next_cursor"]}
    ).json()

    assert [p["slug"] for p in premiere["items"] + seconde["items"]] == [
        d["slug"] for d in DEMO_PRODUCTS
    ]
    assert seconde["next_cursor"] is None


def test_un_brouillon_n_est_pas_servi(base: Engine, client: TestClient) -> None:
    with base.begin() as connexion:
        connexion.execute(
            text("update catalog.product set status = 'draft' where slug = 'tasse-emaillee'")
        )

    assert client.get("/store/v1/products/tasse-emaillee").status_code == 404
    assert [p["slug"] for p in client.get("/store/v1/products").json()["items"]] == [
        "t-shirt-coton-bio"
    ]


def test_les_donnees_de_demonstration_ne_se_dupliquent_pas(base: Engine) -> None:
    with base.begin() as connexion:
        assert seed_demo_catalog(connexion) == 0
        total = connexion.execute(text("select count(*) from catalog.product")).scalar_one()

    assert total == len(DEMO_PRODUCTS)


@pytest.mark.parametrize(
    "colonne, valeur",
    [
        ("price_amount", "-1"),
        ("status", "'vendu'"),
        ("price_currency", "'eur'"),
        ("title", "'  '"),
        ("slug", "'t-shirt-coton-bio'"),
    ],
)
def test_la_base_refuse_un_produit_invalide(base: Engine, colonne: str, valeur: str) -> None:
    valeurs = {
        "id": "gen_random_uuid()",
        "title": "'Produit'",
        "slug": "'nouveau'",
        "status": "'published'",
        "price_amount": "100",
        "price_currency": "'EUR'",
    } | {colonne: valeur}
    sql = (
        f"insert into catalog.product ({', '.join(valeurs)}) "  # noqa: S608 (valeurs du test)
        f"values ({', '.join(valeurs.values())})"
    )

    with pytest.raises(IntegrityError), base.begin() as connexion:
        connexion.execute(text(sql))


def test_la_table_declaree_correspond_a_la_migration(base: Engine) -> None:
    en_base = {c["name"]: c["nullable"] for c in inspect(base).get_columns("product", "catalog")}
    declaree = {c.name: c.nullable for c in product_table.columns}

    assert en_base == declaree
