"""Configuration de l'application, lue dans les variables d'environnement.

En local, les valeurs viennent du fichier ``.env`` (modèle : ``.env.example``). En CI et sur
les serveurs, des vraies variables d'environnement. Aucun secret n'a de valeur par défaut.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Literal["dev", "test", "recette", "prod"] = "dev"
    database_url: str = Field(
        description="URL SQLAlchemy de PostgreSQL, pilote psycopg : postgresql+psycopg://...",
    )
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    stripe_secret_key: SecretStr | None = Field(
        default=None, description="Clé secrète Stripe ; sk_test_ en dehors de la production."
    )
    stripe_webhook_secret: SecretStr | None = Field(
        default=None, description="Secret de signature des webhooks (whsec_...), donné par Stripe."
    )

    @model_validator(mode="after")
    def refuse_live_keys_outside_prod(self) -> Settings:
        """Une clé live hors production débiterait de vraies cartes : on refuse de démarrer."""
        key = self.stripe_secret_key.get_secret_value() if self.stripe_secret_key else ""
        if key and self.environment != "prod" and not key.startswith(("sk_test_", "rk_test_")):
            raise ValueError("clé Stripe live refusée hors production : utiliser une clé sk_test_")
        return self


@lru_cache
def get_settings() -> Settings:
    """Renvoie la configuration, lue une seule fois par processus."""
    return Settings()  # type: ignore[call-arg]  # database_url vient de l'environnement
