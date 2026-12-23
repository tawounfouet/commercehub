"""Événements publiés par la commande (docs/interfaces.md, section 6.3)."""

from dataclasses import dataclass

from commercehub.modules.order.domain.ids import OrderId
from commercehub.modules.order.domain.order import Order
from commercehub.modules.payment.public import PaymentId
from commercehub.shared.events import DomainEvent
from commercehub.shared.money import Money


@dataclass(frozen=True, slots=True)
class PaidLine:
    title: str
    quantity: int
    total: Money


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderPaid(DomainEvent):
    """La commande est payée (``order.paid``). En N0 : la notification l'écoute."""

    TYPE = "order.paid"

    order_id: OrderId
    number: str
    payment_id: PaymentId
    customer_email: str | None
    lines: tuple[PaidLine, ...]
    total: Money

    @classmethod
    def of(cls, order: Order, payment_id: PaymentId) -> OrderPaid:
        return cls(
            order_id=order.id,
            number=order.number,
            payment_id=payment_id,
            customer_email=order.email,
            lines=tuple(PaidLine(li.product_title, li.quantity, li.total) for li in order.lines),
            total=order.total,
        )
