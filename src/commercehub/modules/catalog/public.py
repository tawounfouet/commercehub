"""Interface publique du module catalog.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie).
Les fonctions de service et les DTO arrivent avec les issues métier.
"""

from commercehub.shared.ids import EntityId


class ProductId(EntityId, prefix="prod"):
    """Produit. Forme de l'API : ``prod_...``."""


class VariantId(EntityId, prefix="var"):
    """Variante d'un produit. Forme de l'API : ``var_...``."""


__all__ = ["ProductId", "VariantId"]
