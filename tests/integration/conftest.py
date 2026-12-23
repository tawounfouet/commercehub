import os
from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import OperationalError


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """Moteur vers la base de test ; les tests d'intégration sont ignorés sans DATABASE_URL."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL absente : pas de PostgreSQL pour les tests d'intégration")
    moteur = create_engine(url)
    try:
        with moteur.connect() as connexion:
            connexion.execute(text("select 1"))
    except OperationalError as erreur:
        pytest.skip(f"PostgreSQL injoignable : {erreur.orig}")
    yield moteur
    moteur.dispose()
