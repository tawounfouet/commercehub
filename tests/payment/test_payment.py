import uuid
from datetime import UTC, datetime

import pytest

from commercehub.modules.payment.domain.payment import (
    Payment,
    PaymentAmountMismatch,
    PaymentStatus,
)
from commercehub.shared.money import Money


def paiement(montant: int = 5980) -> Payment:
    return Payment.start(uuid.uuid7(), "pi_1", Money(montant, "EUR"), datetime.now(UTC))


def test_un_paiement_commence_en_attente() -> None:
    nouveau = paiement()

    assert nouveau.status is PaymentStatus.PENDING
    assert nouveau.captured_amount == Money(0, "EUR")
    assert str(nouveau.id).startswith("pay_")


def test_la_confirmation_de_stripe_capture_le_paiement_une_seule_fois() -> None:
    nouveau = paiement()

    assert nouveau.capture(Money(5980, "EUR")) is True
    assert nouveau.capture(Money(5980, "EUR")) is False
    assert nouveau.status is PaymentStatus.CAPTURED
    assert nouveau.captured_amount == Money(5980, "EUR")


@pytest.mark.parametrize("recu", [Money(5979, "EUR"), Money(5980, "USD")])
def test_un_autre_montant_ou_une_autre_devise_est_refuse(recu: Money) -> None:
    nouveau = paiement()

    with pytest.raises(PaymentAmountMismatch):
        nouveau.capture(recu)
    assert nouveau.status is PaymentStatus.PENDING
