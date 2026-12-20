"""Interface publique du module cart.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie).
Les fonctions de service et les DTO arrivent avec les issues métier.
"""

from commercehub.shared.ids import EntityId


class CartId(EntityId, prefix="cart"):
    """Panier. Forme de l'API : ``cart_...``."""


class CartLineId(EntityId, prefix="cli"):
    """Ligne de panier. Forme de l'API : ``cli_...``."""


__all__ = ["CartId", "CartLineId"]
