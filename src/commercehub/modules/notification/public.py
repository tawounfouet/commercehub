"""Interface publique du module notification.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie). La
notification ne renvoie rien à l'appelant : un échec d'envoi est journalisé, sans exception
(docs/interfaces.md, section 5.5).
"""

from commercehub.modules.notification.application.emails import (
    EmailMessage,
    EmailSender,
    send_order_confirmation,
)
from commercehub.modules.order.public import OrderPaid


class NotificationService:
    """Service de notification, appelé à la réception des événements qu'il écoute."""

    def __init__(self, sender: EmailSender) -> None:
        self._sender = sender

    def on_order_paid(self, event: OrderPaid) -> bool:
        """Confirmation de commande ; ``False`` si elle n'a pas pu partir."""
        return send_order_confirmation(self._sender, event)


__all__ = ["EmailMessage", "EmailSender", "NotificationService"]
