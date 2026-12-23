"""Interface publique du module catalog.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie).
Les fonctions de service et les DTO arrivent avec les issues métier.
"""

from commercehub.modules.catalog.domain.ids import ProductId, VariantId

__all__ = ["ProductId", "VariantId"]
