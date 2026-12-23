import logging
import uuid

import pytest

from commercehub.modules.notification.application.emails import (
    format_money,
    order_confirmation,
    send_order_confirmation,
)
from commercehub.modules.notification.infrastructure.senders import LoggingEmailSender
from commercehub.modules.order.public import OrderId, OrderPaid, PaidLine
from commercehub.modules.payment.public import PaymentId
from commercehub.shared.money import Money
from tests.fakes import FakeMailer

NBSP, NNBSP = "\u00a0", "\u202f"


def payee(email: str | None = "client@example.com", titre: str = "T-shirt coton bio") -> OrderPaid:
    return OrderPaid(
        order_id=OrderId(uuid.UUID(int=1)),
        number="CH-000042",
        payment_id=PaymentId.new(),
        customer_email=email,
        lines=(
            PaidLine(titre, 2, Money(5980, "EUR")),
            PaidLine("Tasse émaillée", 1, Money(1450, "EUR")),
        ),
        total=Money(7430, "EUR"),
    )


@pytest.mark.parametrize(
    ("montant", "attendu"),
    [
        (Money(2990, "EUR"), f"29,90{NBSP}€"),
        (Money(123450, "EUR"), f"1{NNBSP}234,50{NBSP}€"),
        (Money(0, "EUR"), f"0,00{NBSP}€"),
        (Money(-1450, "EUR"), f"-14,50{NBSP}€"),
        (Money(5000, "XAF"), f"5{NNBSP}000{NBSP}XAF"),
    ],
)
def test_les_montants_sont_ecrits_a_la_francaise(montant: Money, attendu: str) -> None:
    assert format_money(montant) == attendu


def test_la_confirmation_contient_numero_produits_et_total_ttc() -> None:
    message = order_confirmation(payee())

    assert message.to == "client@example.com"
    assert message.subject == "Commande CH-000042 confirmée"
    for attendu in (
        "CH-000042",
        f"- T-shirt coton bio x 2 : 59,80{NBSP}€",
        f"- Tasse émaillée x 1 : 14,50{NBSP}€",
        f"Total TTC : 74,30{NBSP}€",
    ):
        assert attendu in message.text
    assert f"74,30{NBSP}€" in message.html
    assert message.idempotency_key == f"order-paid-{OrderId(uuid.UUID(int=1))}"


def test_les_titres_sont_echappes_dans_le_html() -> None:
    message = order_confirmation(payee(titre="<script>alert(1)</script>"))

    assert "<script>" not in message.html
    assert "&lt;script&gt;" in message.html


def test_un_echec_d_envoi_est_journalise_sans_exception(caplog: pytest.LogCaptureFixture) -> None:
    facteur = FakeMailer()
    facteur.broken = True

    with caplog.at_level(logging.ERROR):
        assert send_order_confirmation(facteur, payee()) is False

    assert "CH-000042" in caplog.text


def test_une_commande_sans_email_n_envoie_rien(caplog: pytest.LogCaptureFixture) -> None:
    facteur = FakeMailer()

    with caplog.at_level(logging.ERROR):
        assert send_order_confirmation(facteur, payee(email=None)) is False

    assert facteur.sent == []


def test_sans_cle_resend_l_email_va_dans_le_journal(caplog: pytest.LogCaptureFixture) -> None:
    journal = LoggingEmailSender()

    with caplog.at_level(logging.WARNING):
        journal.send(order_confirmation(payee()))

    assert len(journal.sent) == 1
    assert "Commande CH-000042 confirmée" in caplog.text
