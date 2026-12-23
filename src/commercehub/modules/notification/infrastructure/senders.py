"""Envoi des e-mails : Resend, ou le journal quand aucune clé n'est configurée."""

import logging

import resend

from commercehub.modules.notification.application.emails import EmailMessage

logger = logging.getLogger(__name__)


class ResendEmailSender:
    """Implémente ``EmailSender`` avec le SDK officiel de Resend."""

    def __init__(self, api_key: str, from_address: str) -> None:
        self._api_key = api_key
        self._from = from_address

    def send(self, message: EmailMessage) -> None:
        resend.api_key = self._api_key  # le SDK n'a qu'une clé globale
        resend.Emails.send(
            {
                "from": self._from,
                "to": [message.to],
                "subject": message.subject,
                "text": message.text,
                "html": message.html,
            },
            {"idempotency_key": message.idempotency_key},
        )


class LoggingEmailSender:
    """Implémente ``EmailSender`` sans rien envoyer : écrit l'e-mail dans le journal.

    Pour le développement sans compte Resend ; jamais en production.
    """

    def __init__(self) -> None:
        self.sent: list[EmailMessage] = []

    def send(self, message: EmailMessage) -> None:
        self.sent.append(message)
        logger.warning(
            "E-mail non envoyé (RESEND_API_KEY absente) à %s : %s\n%s",
            message.to,
            message.subject,
            message.text,
        )
