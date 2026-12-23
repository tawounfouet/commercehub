"""Accès à PostgreSQL : moteur SQLAlchemy partagé et unit of work.

Chaque module possède son schéma PostgreSQL (docs/architecture.md, section 8) ; les schémas
sont créés par les migrations Alembic, dans ``migrations/``.
"""

import logging
from collections.abc import Callable
from functools import lru_cache
from types import TracebackType
from typing import Self

from sqlalchemy import Connection, Engine, create_engine

from commercehub.shared.config import get_settings

logger = logging.getLogger(__name__)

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

    :meth:`after_commit` garde une action à faire une fois la transaction enregistrée (envoyer
    un e-mail) : elle n'a pas lieu si la transaction est annulée, et son échec est journalisé
    sans défaire ce qui est enregistré.
    """

    def __init__(self, engine: EngineSource) -> None:
        self._engine = engine
        self._connection: Connection | None = None
        self._after_commit: list[Callable[[], None]] = []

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
        self._after_commit.clear()
        if connection is not None:
            connection.rollback()  # sans effet après un commit
            connection.close()

    def commit(self) -> None:
        if self._connection is None:
            raise RuntimeError("commit hors d'un unit of work ouvert")
        self._connection.commit()
        actions, self._after_commit = self._after_commit, []
        for action in actions:
            try:
                action()
            except Exception:
                logger.exception("Action après commit en échec : la transaction reste enregistrée")

    def after_commit(self, action: Callable[[], None]) -> None:
        self._after_commit.append(action)

    def _open(self, connection: Connection) -> None:
        """À redéfinir : créer les repositories sur ``connection``."""
