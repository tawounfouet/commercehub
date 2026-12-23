"""Interface publique du module pricing.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie).
Les fonctions de service et les DTO arrivent avec les issues métier.
"""

from commercehub.shared.ids import EntityId


class PriceId(EntityId, prefix="price"):
    """Prix d'une variante. Forme de l'API : ``price_...``."""


__all__ = ["PriceId"]
