"""Interface publique du module order.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie).
Les services pour les autres modules (``mark_paid``...) arrivent avec le paiement (#9).
"""

from commercehub.modules.order.domain.ids import OrderId, OrderLineId
from commercehub.modules.order.domain.order import OrderStatus

__all__ = ["OrderId", "OrderLineId", "OrderStatus"]
