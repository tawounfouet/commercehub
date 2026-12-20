from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect

RACINE = Path(__file__).resolve().parents[2]
SCHEMAS_N0 = {"catalog", "pricing", "cart", "order", "payment", "notification"}

pytestmark = pytest.mark.integration


def configuration_alembic() -> Config:
    return Config(str(RACINE / "alembic.ini"))


def schemas(engine: Engine) -> set[str]:
    return set(inspect(engine).get_schema_names())


def test_les_migrations_montent_et_descendent(engine: Engine) -> None:
    config = configuration_alembic()

    command.downgrade(config, "base")
    assert schemas(engine).isdisjoint(SCHEMAS_N0)

    command.upgrade(config, "head")
    assert schemas(engine) >= SCHEMAS_N0

    command.downgrade(config, "base")
    command.upgrade(config, "head")
    assert schemas(engine) >= SCHEMAS_N0
