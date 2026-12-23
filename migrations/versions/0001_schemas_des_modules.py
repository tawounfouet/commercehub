"""Créer un schéma PostgreSQL par module de N0.

Révision : 0001
Précédente : aucune
Créée le : 2026-12-20

Le schéma porte le nom du module. ``order`` est un mot réservé de SQL : SQLAlchemy le met
entre guillemets ; dans du SQL écrit à la main, il faut écrire ``"order"``.
"""

from collections.abc import Sequence

from alembic import op
from sqlalchemy.schema import CreateSchema, DropSchema

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMAS_N0 = ("catalog", "pricing", "cart", "order", "payment", "notification")


def upgrade() -> None:
    for schema in SCHEMAS_N0:
        op.execute(CreateSchema(schema, if_not_exists=True))


def downgrade() -> None:
    for schema in reversed(SCHEMAS_N0):
        op.execute(DropSchema(schema, if_exists=True))
