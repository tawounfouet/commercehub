"""Interface publique du module order.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie).
Les fonctions de service et les DTO arrivent avec les issues métier.
"""

from commercehub.shared.ids import EntityId


class OrderId(EntityId, prefix="ord"):
    """Commande. Forme de l'API : ``ord_...``."""


class OrderLineId(EntityId, prefix="oli"):
    """Ligne de commande. Forme de l'API : ``oli_...``."""


__all__ = ["OrderId", "OrderLineId"]
