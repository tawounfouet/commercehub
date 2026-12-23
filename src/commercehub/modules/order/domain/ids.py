"""Identifiants du module order (ADR 0003), réexportés par ``public.py``."""

from commercehub.shared.ids import EntityId


class OrderId(EntityId, prefix="ord"):
    """Commande. Forme de l'API : ``ord_...``."""


class OrderLineId(EntityId, prefix="oli"):
    """Ligne de commande. Forme de l'API : ``oli_...``."""
