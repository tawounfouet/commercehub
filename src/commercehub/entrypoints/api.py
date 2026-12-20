"""Application FastAPI.

Lancement en local : ``uv run uvicorn commercehub.entrypoints.api:app --reload``
"""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel


class Health(BaseModel):
    """Réponse de ``GET /health``."""

    status: Literal["ok"]


def create_app() -> FastAPI:
    """Construit l'application. Les routes des modules s'y ajouteront niveau par niveau."""
    app = FastAPI(title="CommerceHub", version="0.0.1")

    @app.get("/health", tags=["exploitation"])
    def health() -> Health:
        """Indique que l'API répond. Ne vérifie pas encore la base de données."""
        return Health(status="ok")

    return app


app = create_app()


ERREUR_VOLONTAIRE: int = "pas un entier"  # branche jetable : vérifie que la CI échoue
