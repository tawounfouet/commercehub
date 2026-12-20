"""Configuration de l'application, lue dans les variables d'environnement.

En local, les valeurs viennent du fichier ``.env`` (modèle : ``.env.example``). En CI et sur
les serveurs, des vraies variables d'environnement. Aucun secret n'a de valeur par défaut.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Literal["dev", "test", "recette", "prod"] = "dev"
    database_url: str = Field(
        description="URL SQLAlchemy de PostgreSQL, pilote psycopg : postgresql+psycopg://...",
    )
    api_host: str = "127.0.0.1"
    api_port: int = 8000


@lru_cache
def get_settings() -> Settings:
    """Renvoie la configuration, lue une seule fois par processus."""
    return Settings()  # type: ignore[call-arg]  # database_url vient de l'environnement
