"""Interface publique du module order.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie).
Les autres modules écoutent ses événements, comme ``OrderPaid``.
"""

from commercehub.modules.order.application.events import OrderPaid, PaidLine
from commercehub.modules.order.domain.ids import OrderId, OrderLineId
from commercehub.modules.order.domain.order import OrderStatus

__all__ = ["OrderId", "OrderLineId", "OrderPaid", "OrderStatus", "PaidLine"]
