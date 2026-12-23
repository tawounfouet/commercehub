"""Accès à PostgreSQL : moteur SQLAlchemy partagé et unit of work.

Chaque module possède son schéma PostgreSQL (docs/architecture.md, section 8) ; les schémas
sont créés par les migrations Alembic, dans ``migrations/``.
"""

from collections.abc import Callable
from functools import lru_cache
from types import TracebackType
from typing import Self

from sqlalchemy import Connection, Engine, create_engine

from commercehub.shared.config import get_settings

type EngineSource = Engine | Callable[[], Engine]
"""Un moteur, ou une fonction qui le crée au premier usage (l'application démarre sans base)."""


@lru_cache
def get_engine() -> Engine:
    """Renvoie le moteur SQLAlchemy de l'application, créé au premier appel."""
    return create_engine(get_settings().database_url, pool_pre_ping=True)


def resolve_engine(source: EngineSource) -> Engine:
    return source if isinstance(source, Engine) else source()


class SqlUnitOfWork:
    """Une transaction PostgreSQL pour un cas d'usage (*Architecture Patterns with Python*, ch. 6).

    Usage : ``with uow: ...; uow.commit()``. Sans ``commit()``, tout est annulé à la sortie,
    y compris quand une exception remonte. Les sous-classes créent leurs repositories sur la
    connexion dans :meth:`_open`.
    """

    def __init__(self, engine: EngineSource) -> None:
        self._engine = engine
        self._connection: Connection | None = None

    def __enter__(self) -> Self:
        if self._connection is not None:
            raise RuntimeError("unit of work déjà ouvert")
        self._connection = resolve_engine(self._engine).connect()
        self._connection.begin()
        self._open(self._connection)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        connection, self._connection = self._connection, None
        if connection is not None:
            connection.rollback()  # sans effet après un commit
            connection.close()

    def commit(self) -> None:
        if self._connection is None:
            raise RuntimeError("commit hors d'un unit of work ouvert")
        self._connection.commit()

    def _open(self, connection: Connection) -> None:
        """À redéfinir : créer les repositories sur ``connection``."""
