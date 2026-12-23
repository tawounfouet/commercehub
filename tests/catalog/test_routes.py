import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from commercehub.entrypoints import problems
from commercehub.modules.catalog.api.routes import build_router
from commercehub.modules.catalog.domain.product import ProductStatus
from tests.catalog.fakes import InMemoryProductRepository, make_product

PROBLEM = "application/problem+json"


@pytest.fixture
def depot() -> InMemoryProductRepository:
    return InMemoryProductRepository(
        [
            make_product(slug="t-shirt-coton-bio"),
            make_product(title="Tasse", slug="tasse", amount=1450),
            make_product(slug="brouillon", status=ProductStatus.DRAFT),
        ]
    )


@pytest.fixture
def client(depot: InMemoryProductRepository) -> TestClient:
    app = FastAPI()
    problems.install(app)
    app.include_router(build_router(lambda: depot))
    return TestClient(app)


def test_liste_des_produits(client: TestClient) -> None:
    response = client.get("/store/v1/products")

    assert response.status_code == 200
    corps = response.json()
    assert [p["slug"] for p in corps["items"]] == ["t-shirt-coton-bio", "tasse"]
    assert corps["items"][1]["price"] == {"amount": 1450, "currency": "EUR"}
    assert corps["next_cursor"] is None


def test_pagination_par_curseur(client: TestClient) -> None:
    premiere = client.get("/store/v1/products", params={"limit": 1}).json()
    seconde = client.get(
        "/store/v1/products", params={"limit": 1, "cursor": premiere["next_cursor"]}
    ).json()

    assert [p["slug"] for p in premiere["items"]] == ["t-shirt-coton-bio"]
    assert [p["slug"] for p in seconde["items"]] == ["tasse"]
    assert seconde["next_cursor"] is None


def test_fiche_produit(client: TestClient, depot: InMemoryProductRepository) -> None:
    par_slug = client.get("/store/v1/products/tasse").json()
    par_id = client.get(f"/store/v1/products/{par_slug['id']}").json()

    assert par_slug == par_id
    assert set(par_slug) == {"id", "title", "slug", "price"}
    assert par_slug["id"].startswith("prod_")


def test_produit_introuvable_au_format_problem_details(client: TestClient) -> None:
    response = client.get("/store/v1/products/brouillon")

    assert response.status_code == 404
    assert response.headers["content-type"] == PROBLEM
    assert response.json() == {
        "type": "https://docs.commercehub.example/errors/not-found",
        "title": "Ressource introuvable",
        "status": 404,
        "code": "NOT_FOUND",
        "detail": "Aucun produit publié ne correspond à « brouillon ».",
        "instance": "/store/v1/products/brouillon",
    }


def test_parametre_invalide(client: TestClient) -> None:
    response = client.get("/store/v1/products", params={"limit": 0})

    assert response.status_code == 422
    assert response.headers["content-type"] == PROBLEM
    corps = response.json()
    assert corps["code"] == "VALIDATION_ERROR"
    assert [e["field"] for e in corps["errors"]] == ["limit"]


def test_curseur_illisible(client: TestClient) -> None:
    corps = client.get("/store/v1/products", params={"cursor": "!!!"}).json()

    assert corps["status"] == 422
    assert corps["errors"] == [{"field": "cursor", "message": "curseur de pagination illisible"}]


def test_route_inconnue(client: TestClient) -> None:
    response = client.get("/store/v1/inconnu")

    assert response.status_code == 404
    assert response.headers["content-type"] == PROBLEM
    assert response.json()["code"] == "NOT_FOUND"
