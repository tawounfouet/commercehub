"""Repository SQL des paniers, sur la connexion d'un unit of work."""

import sqlalchemy as sa
from sqlalchemy import Connection
from sqlalchemy.dialects.postgresql import insert

from commercehub.modules.cart.domain.cart import Cart, CartLine, CartStatus
from commercehub.modules.cart.domain.ids import CartId, CartLineId
from commercehub.modules.cart.infrastructure.tables import cart as cart_table
from commercehub.modules.cart.infrastructure.tables import cart_line as line_table
from commercehub.modules.catalog.public import ProductId
from commercehub.shared.money import Money


class SqlCartRepository:
    """Implémente ``CartRepository``. Les lignes gardent leur ordre d'ajout (``position``)."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def add(self, cart: Cart) -> None:
        self._connection.execute(
            cart_table.insert().values(
                id=cart.id.value,
                status=cart.status.value,
                currency=cart.currency,
                order_id=cart.order_id,
                email=cart.email,
                created_at=cart.created_at,
            )
        )
        self._save_lines(cart)

    def get(self, cart_id: CartId, *, for_update: bool = False) -> Cart | None:
        query = sa.select(cart_table).where(cart_table.c.id == cart_id.value)
        if for_update:
            query = query.with_for_update()
        row = self._connection.execute(query).mappings().first()
        if row is None:
            return None
        lines = self._connection.execute(
            sa.select(line_table)
            .where(line_table.c.cart_id == cart_id.value)
            .order_by(line_table.c.position)
        ).mappings()
        currency = row["currency"].strip()
        return Cart(
            id=cart_id,
            currency=currency,
            created_at=row["created_at"],
            status=CartStatus(row["status"]),
            lines=[
                CartLine(
                    id=CartLineId(line["id"]),
                    product_id=ProductId(line["product_id"]),
                    product_title=line["product_title"],
                    quantity=line["quantity"],
                    unit_price=Money(line["unit_amount"], currency),
                )
                for line in lines
            ],
            order_id=row["order_id"],
            email=row["email"],
        )

    def save(self, cart: Cart) -> None:
        self._connection.execute(
            cart_table.update()
            .where(cart_table.c.id == cart.id.value)
            .values(status=cart.status.value, order_id=cart.order_id, email=cart.email)
        )
        self._save_lines(cart)

    def _save_lines(self, cart: Cart) -> None:
        # Les lignes ne sont jamais retirées en N0 (retrait en N2) : insérer ou mettre à jour.
        for position, line in enumerate(cart.lines):
            statement = insert(line_table).values(
                id=line.id.value,
                cart_id=cart.id.value,
                position=position,
                product_id=line.product_id.value,
                product_title=line.product_title,
                quantity=line.quantity,
                unit_amount=line.unit_price.amount,
            )
            self._connection.execute(
                statement.on_conflict_do_update(
                    index_elements=[line_table.c.id],
                    set_={"quantity": statement.excluded.quantity},
                )
            )
