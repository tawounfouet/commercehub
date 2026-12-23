"""Repository SQL des commandes, sur la connexion d'un unit of work."""

import sqlalchemy as sa
from sqlalchemy import Connection
from sqlalchemy.dialects.postgresql import insert

from commercehub.modules.cart.public import CartId
from commercehub.modules.catalog.public import ProductId
from commercehub.modules.order.application.checkout import CheckoutRequest
from commercehub.modules.order.domain.ids import OrderId, OrderLineId
from commercehub.modules.order.domain.order import Order, OrderLine, OrderStatus, format_number
from commercehub.modules.order.infrastructure.tables import checkout_request, order_number_seq
from commercehub.modules.order.infrastructure.tables import order as order_table
from commercehub.modules.order.infrastructure.tables import order_line as line_table
from commercehub.shared.money import Money


class SqlOrderRepository:
    """Implémente ``OrderRepository``."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def next_number(self) -> str:
        # Une séquence PostgreSQL : unique même entre transactions concurrentes. Un numéro
        # pris par une transaction annulée est perdu (trou dans la suite), ce qui est accepté.
        return format_number(self._connection.execute(order_number_seq.next_value()).scalar_one())

    def add(self, order: Order) -> None:
        self._connection.execute(
            order_table.insert().values(
                id=order.id.value,
                number=order.number,
                cart_id=order.cart_id.value,
                status=order.status.value,
                currency=order.currency,
                subtotal=order.subtotal.amount,
                discount_total=order.discount_total.amount,
                tax_total=order.tax_total.amount,
                shipping_total=order.shipping_total.amount,
                total=order.total.amount,
                placed_at=order.placed_at,
                email=order.email,
            )
        )
        self._connection.execute(
            line_table.insert(),
            [
                {
                    "id": line.id.value,
                    "order_id": order.id.value,
                    "position": position,
                    "product_id": line.product_id.value,
                    "product_title": line.product_title,
                    "quantity": line.quantity,
                    "unit_amount": line.unit_price.amount,
                }
                for position, line in enumerate(order.lines)
            ],
        )

    def update_status(self, order: Order) -> None:
        self._connection.execute(
            order_table.update()
            .where(order_table.c.id == order.id.value)
            .values(status=order.status.value)
        )

    def get(self, order_id: OrderId, *, for_update: bool = False) -> Order | None:
        query = sa.select(order_table).where(order_table.c.id == order_id.value)
        if for_update:
            query = query.with_for_update()
        row = self._connection.execute(query).mappings().first()
        if row is None:
            return None
        currency = row["currency"].strip()
        lines = self._connection.execute(
            sa.select(line_table)
            .where(line_table.c.order_id == order_id.value)
            .order_by(line_table.c.position)
        ).mappings()
        return Order(
            id=order_id,
            number=row["number"],
            cart_id=CartId(row["cart_id"]),
            status=OrderStatus(row["status"]),
            currency=currency,
            lines=tuple(
                OrderLine(
                    id=OrderLineId(line["id"]),
                    product_id=ProductId(line["product_id"]),
                    product_title=line["product_title"],
                    quantity=line["quantity"],
                    unit_price=Money(line["unit_amount"], currency),
                )
                for line in lines
            ),
            subtotal=Money(row["subtotal"], currency),
            discount_total=Money(row["discount_total"], currency),
            tax_total=Money(row["tax_total"], currency),
            shipping_total=Money(row["shipping_total"], currency),
            total=Money(row["total"], currency),
            placed_at=row["placed_at"],
            email=row["email"],
        )


class SqlCheckoutRequests:
    """Implémente ``CheckoutRequests`` : une ligne par clé d'idempotence."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def claim(self, key: str, cart_id: CartId) -> CheckoutRequest | None:
        inserted = self._connection.execute(
            insert(checkout_request)
            .values(idempotency_key=key, cart_id=cart_id.value)
            .on_conflict_do_nothing(index_elements=["idempotency_key"])
            .returning(checkout_request.c.idempotency_key)
        ).first()
        if inserted is not None:
            return None
        row = (
            self._connection.execute(
                sa.select(checkout_request).where(checkout_request.c.idempotency_key == key)
            )
            .mappings()
            .one()
        )
        return CheckoutRequest(cart_id=row["cart_id"], order_id=row["order_id"])

    def attach(self, key: str, order_id: OrderId) -> None:
        self._connection.execute(
            checkout_request.update()
            .where(checkout_request.c.idempotency_key == key)
            .values(order_id=order_id.value)
        )
