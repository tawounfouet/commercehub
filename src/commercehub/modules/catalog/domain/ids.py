"""Identifiants du module catalog (ADR 0003), réexportés par ``public.py``.

Ils vivent dans le domaine pour que le domaine ne dépende pas de ``public.py`` : l'interface
publique importe le domaine et les services, jamais l'inverse.
"""

from commercehub.shared.ids import EntityId


class ProductId(EntityId, prefix="prod"):
    """Produit. Forme de l'API : ``prod_...``."""


class VariantId(EntityId, prefix="var"):
    """Variante d'un produit (à partir de N1). Forme de l'API : ``var_...``."""
