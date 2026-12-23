"""Interface publique du module payment.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie).
Les fonctions de service et les DTO arrivent avec les issues métier.
"""

from commercehub.shared.ids import EntityId


class PaymentId(EntityId, prefix="pay"):
    """Paiement. Forme de l'API : ``pay_...``."""


__all__ = ["PaymentId"]
