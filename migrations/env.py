"""Environnement Alembic de CommerceHub.

Une seule histoire de migrations pour tout le monolithe ; chaque migration ne touche que le
schéma d'un module (docs/architecture.md, section 8). Le découpage en branches par module
pourra être revu dans l'ADR 0001.
"""

from alembic import context
from sqlalchemy import create_engine, pool

from commercehub.shared.config import get_settings

# Les tables des modules seront déclarées au fil des issues ; Alembic ne compare encore rien.
target_metadata = None


def run_migrations_offline() -> None:
    """Écrit le SQL sans se connecter (``alembic upgrade head --sql``)."""
    context.configure(
        url=get_settings().database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        include_schemas=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Applique les migrations sur la base."""
    engine = create_engine(get_settings().database_url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_schemas=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
