"""Application FastAPI : assemble les routes des modules et leurs dépendances.

Lancement en local : ``uv run commercehub serve``
"""

from collections.abc import Callable
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy import Engine

from commercehub.entrypoints import problems
from commercehub.modules.catalog.api.routes import build_router as catalog_router
from commercehub.modules.catalog.application.products import ProductRepository
from commercehub.modules.catalog.infrastructure.repository import SqlProductRepository
from commercehub.shared.db import get_engine


class Health(BaseModel):
    """Réponse de ``GET /health``."""

    status: Literal["ok"]


def create_app(engine: Engine | Callable[[], Engine] = get_engine) -> FastAPI:
    """Construit l'application.

    ``engine`` est le moteur SQLAlchemy, ou la fonction qui le crée : par défaut celle de
    ``shared.db``, appelée seulement à la première requête qui lit la base.
    """
    app = FastAPI(title="CommerceHub", version="0.0.1")
    problems.install(app)

    @app.get("/health", tags=["exploitation"])
    def health() -> Health:
        """Indique que l'API répond. Ne vérifie pas encore la base de données."""
        return Health(status="ok")

    products = SqlProductRepository(engine)

    def product_repository() -> ProductRepository:
        return products

    app.include_router(catalog_router(product_repository))
    return app


app = create_app()
