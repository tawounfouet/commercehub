"""Le unit of work SQL et ses actions après commit, sur SQLite en mémoire (sans PostgreSQL)."""

import logging

import pytest
import sqlalchemy as sa

from commercehub.shared.db import SqlUnitOfWork

TABLE = sa.table("note", sa.column("texte"))


@pytest.fixture
def moteur() -> sa.Engine:
    engine = sa.create_engine("sqlite://", poolclass=sa.StaticPool)
    with engine.begin() as connexion:
        connexion.execute(sa.text("create table note (texte text)"))
    return engine


class Uow(SqlUnitOfWork):
    def _open(self, connection: sa.Connection) -> None:
        self.connection = connection


def notes(engine: sa.Engine) -> list[str]:
    with engine.connect() as connexion:
        return list(connexion.execute(sa.text("select texte from note")).scalars())


def test_l_action_apres_commit_suit_le_commit(moteur: sa.Engine) -> None:
    faites: list[str] = []
    with Uow(moteur) as uow:
        uow.connection.execute(TABLE.insert().values(texte="a"))
        uow.after_commit(lambda: faites.append("e-mail"))
        assert faites == []
        uow.commit()

    assert faites == ["e-mail"]
    assert notes(moteur) == ["a"]


def test_sans_commit_ni_ecriture_ni_action(moteur: sa.Engine) -> None:
    faites: list[str] = []

    def cas_d_usage_en_panne() -> None:
        with Uow(moteur) as uow:
            uow.connection.execute(TABLE.insert().values(texte="a"))
            uow.after_commit(lambda: faites.append("e-mail"))
            raise RuntimeError("panne")

    with pytest.raises(RuntimeError):
        cas_d_usage_en_panne()

    assert faites == []
    assert notes(moteur) == []


def test_l_echec_d_une_action_ne_defait_pas_le_commit(
    moteur: sa.Engine, caplog: pytest.LogCaptureFixture
) -> None:
    def en_panne() -> None:
        raise ConnectionError("Resend injoignable")

    with caplog.at_level(logging.ERROR), Uow(moteur) as uow:
        uow.connection.execute(TABLE.insert().values(texte="a"))
        uow.after_commit(en_panne)
        uow.commit()

    assert notes(moteur) == ["a"]
    assert "après commit" in caplog.text
