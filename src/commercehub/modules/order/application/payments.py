"""Réaction de la commande au paiement : passer à ``paid`` quand Stripe l'a confirmé.

Appelé à la réception de l'événement ``PaymentSucceeded``, dans la transaction du webhook.
C'est le seul chemin vers ``paid`` : ni la vitrine, ni le navigateur ne peuvent le prendre.
La commande publie alors ``OrderPaid``, une seule fois par commande.
"""

import logging

from commercehub.modules.order.application.checkout import OrderRepository
from commercehub.modules.order.application.events import OrderPaid
from commercehub.modules.order.domain.ids import OrderId
from commercehub.modules.order.domain.order import OrderStatus
from commercehub.modules.payment.public import PaymentSucceeded
from commercehub.shared.events import EventPublisher

logger = logging.getLogger(__name__)


def on_payment_succeeded(
    orders: OrderRepository, events: EventPublisher, event: PaymentSucceeded
) -> bool:
    """Marque la commande payée. Renvoie ``False`` quand il n'y a rien à faire."""
    order = orders.get(OrderId(event.order_id), for_update=True)
    if order is None:
        logger.error("Paiement %s pour une commande inconnue %s", event.payment_id, event.order_id)
        return False
    if order.status is OrderStatus.PAID:
        return False  # événement rejoué : déjà fait
    if event.amount != order.total:
        # Ne devrait pas arriver : le montant de l'intention est celui de la commande. On ne
        # marque pas payée une commande pour un autre montant ; à traiter à la main en N0.
        logger.error(
            "Paiement %s de %s pour la commande %s de %s",
            event.payment_id,
            event.amount,
            order.number,
            order.total,
        )
        return False
    paid = order.mark_paid()
    orders.update_status(paid)
    events.publish(OrderPaid.of(paid, event.payment_id))
    return True
