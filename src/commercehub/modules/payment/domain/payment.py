"""Le paiement : le reflet, chez nous, d'une intention de paiement Stripe.

Il est créé ``pending`` à la validation du panier et ne devient ``captured`` qu'à la
réception du webhook signé de Stripe (docs/interfaces.md, section 7), jamais sur la parole
du navigateur.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from commercehub.modules.payment.domain.ids import PaymentId
from commercehub.shared.errors import DomainError, NotFound
from commercehub.shared.money import Money


class PaymentStatus(StrEnum):
    """Statuts du paiement (docs/modelisation.md, section 7.2). N0 : pending et captured."""

    PENDING = "pending"
    AUTHORIZED = "authorized"
    CAPTURED = "captured"
    FAILED = "failed"
    CANCELED = "canceled"
    PARTIALLY_REFUNDED = "partially_refunded"
    REFUNDED = "refunded"


class PaymentNotFound(NotFound):
    """Paiement inconnu."""


class PaymentProviderUnavailable(DomainError):
    """Stripe injoignable, ou pas configuré."""

    code = "PAYMENT_PROVIDER_UNAVAILABLE"
    status = 503
    title = "Prestataire de paiement indisponible"


class InvalidWebhookSignature(DomainError):
    """Requête qui ne vient pas de Stripe, ou modifiée en route : rien n'est traité."""

    code = "INVALID_SIGNATURE"
    status = 400
    title = "Signature invalide"


class PaymentAmountMismatch(ValueError):
    """Stripe annonce un montant ou une devise qui ne correspond pas au paiement."""


@dataclass(slots=True)
class Payment:
    id: PaymentId
    order_id: uuid.UUID
    """Commande payée. UUID brut : le paiement ne dépend pas du module order."""
    provider_ref: str
    amount: Money
    captured_amount: Money
    created_at: datetime
    status: PaymentStatus = PaymentStatus.PENDING
    provider: str = "stripe"

    @classmethod
    def start(cls, order_id: uuid.UUID, provider_ref: str, amount: Money, now: datetime) -> Payment:
        return cls(
            id=PaymentId.new(),
            order_id=order_id,
            provider_ref=provider_ref,
            amount=amount,
            captured_amount=Money.zero(amount.currency),
            created_at=now,
        )

    def capture(self, received: Money) -> bool:
        """Enregistre la confirmation de Stripe. Renvoie ``False`` si elle l'était déjà."""
        if self.status is PaymentStatus.CAPTURED:
            return False
        if received != self.amount:
            raise PaymentAmountMismatch(
                f"Stripe annonce {received} pour un paiement de {self.amount}."
            )
        self.status = PaymentStatus.CAPTURED
        self.captured_amount = received
        return True
