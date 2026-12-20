"""Accès à PostgreSQL : moteur SQLAlchemy partagé.

Chaque module possède son schéma PostgreSQL (docs/architecture.md, section 8) ; les schémas
sont créés par les migrations Alembic, dans ``migrations/``.
"""

from functools import lru_cache

from sqlalchemy import Engine, create_engine

from commercehub.shared.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Renvoie le moteur SQLAlchemy de l'application, créé au premier appel."""
    return create_engine(get_settings().database_url, pool_pre_ping=True)
