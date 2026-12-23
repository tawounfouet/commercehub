"""Identifiants du module cart (ADR 0003), réexportés par ``public.py``."""

from commercehub.shared.ids import EntityId


class CartId(EntityId, prefix="cart"):
    """Panier. Forme de l'API : ``cart_...``."""


class CartLineId(EntityId, prefix="cli"):
    """Ligne de panier. Forme de l'API : ``cli_...``."""
