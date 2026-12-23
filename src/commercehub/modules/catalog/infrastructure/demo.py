"""Données de démonstration du catalogue : fictives, réinsérables sans doublon."""

import sqlalchemy as sa
from sqlalchemy import Connection
from sqlalchemy.dialects.postgresql import insert

from commercehub.modules.catalog.domain.ids import ProductId
from commercehub.modules.catalog.infrastructure.tables import product as product_table

DEMO_PRODUCTS = (
    {"title": "T-shirt coton bio", "slug": "t-shirt-coton-bio", "amount": 2990},
    {"title": "Tasse émaillée", "slug": "tasse-emaillee", "amount": 1450},
)
"""Deux produits publiés en euros : de quoi voir la liste et la pagination à l'œil."""


def seed_demo_catalog(connection: Connection) -> int:
    """Insère les produits de démonstration absents (repérés par leur slug).

    Renvoie le nombre de produits insérés : 0 au deuxième appel.
    """
    inserted = 0
    for demo in DEMO_PRODUCTS:
        statement = (
            insert(product_table)
            .values(
                id=ProductId.new().value,
                title=demo["title"],
                slug=demo["slug"],
                status="published",
                price_amount=demo["amount"],
                price_currency="EUR",
                created_at=sa.func.now(),
            )
            .on_conflict_do_nothing(index_elements=["slug"])
            .returning(product_table.c.id)
        )
        # RETURNING plutôt que rowcount, que le pilote ne renseigne pas de façon fiable ici.
        inserted += len(connection.execute(statement).all())
    return inserted
