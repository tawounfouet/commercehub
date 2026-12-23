"""Identifiants du module payment (ADR 0003), réexportés par ``public.py``."""

from commercehub.shared.ids import EntityId


class PaymentId(EntityId, prefix="pay"):
    """Paiement. Forme de l'API : ``pay_...``."""
