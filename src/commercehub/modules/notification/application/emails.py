"""E-mails transactionnels : la confirmation de commande en N0.

Le module notification écoute ``order.paid`` (docs/interfaces.md, section 6.3). Un échec
d'envoi ne remonte jamais à l'appelant (section 5.5) : il est journalisé. En N3, le worker de
l'outbox rejouera les envois en échec.
"""

import html
import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from commercehub.modules.order.public import OrderPaid
from commercehub.shared.money import Money

logger = logging.getLogger(__name__)

SHOP_NAME = "CommerceHub"


@dataclass(frozen=True, slots=True)
class EmailMessage:
    to: str
    subject: str
    text: str
    html: str
    idempotency_key: str
    """Le même message envoyé deux fois n'arrive qu'une fois (Resend garde la clé 24 heures)."""


class EmailSender(Protocol):
    def send(self, message: EmailMessage) -> None: ...


def format_money(money: Money) -> str:
    """Montant à la française : ``29,90 €``, ``1 234,50 €`` (espaces insécables)."""
    value = money.to_decimal()
    digits = f"{abs(value):,.{money.exponent}f}".replace(",", "\u202f").replace(".", ",")
    sign = "-" if value < Decimal(0) else ""
    symbol = {"EUR": "€", "USD": "$", "GBP": "£"}.get(money.currency, money.currency)
    return f"{sign}{digits}\u00a0{symbol}"


def order_confirmation(event: OrderPaid) -> EmailMessage:
    """La confirmation de commande : numéro, produits, total TTC."""
    if not event.customer_email:
        raise ValueError(f"commande {event.number} sans e-mail")
    lines = [(f"{line.title} x {line.quantity}", format_money(line.total)) for line in event.lines]
    total = format_money(event.total)
    text = "\n".join(
        [
            "Bonjour,",
            "",
            f"Votre paiement est confirmé : merci pour votre commande {event.number}.",
            "",
            *(f"- {label} : {amount}" for label, amount in lines),
            "",
            f"Total TTC : {total}",
            "",
            f"L'équipe {SHOP_NAME}",
        ]
    )
    rows = "".join(
        f'<tr><td style="padding:4px 16px 4px 0">{html.escape(label)}</td>'
        f'<td style="padding:4px 0;text-align:right">{amount}</td></tr>'
        for label, amount in lines
    )
    body = (
        '<div style="font-family:system-ui,sans-serif;color:#1b1d22;max-width:560px">'
        "<p>Bonjour,</p>"
        f"<p>Votre paiement est confirmé : merci pour votre commande "
        f"<strong>{html.escape(event.number)}</strong>.</p>"
        f'<table style="border-collapse:collapse">{rows}'
        '<tr><td style="padding:8px 16px 0 0;border-top:1px solid #d5d7dc"><strong>Total TTC'
        f'</strong></td><td style="padding:8px 0 0;border-top:1px solid #d5d7dc;'
        f'text-align:right"><strong>{total}</strong></td></tr></table>'
        f"<p>L'équipe {SHOP_NAME}</p></div>"
    )
    return EmailMessage(
        to=event.customer_email,
        subject=f"Commande {event.number} confirmée",
        text=text,
        html=body,
        idempotency_key=f"order-paid-{event.order_id}",
    )


def send_order_confirmation(sender: EmailSender, event: OrderPaid) -> bool:
    """Envoie la confirmation ; ``False`` en cas d'échec, journalisé, sans exception."""
    try:
        sender.send(order_confirmation(event))
    except Exception:
        logger.exception("Confirmation de la commande %s non envoyée", event.number)
        return False
    return True
