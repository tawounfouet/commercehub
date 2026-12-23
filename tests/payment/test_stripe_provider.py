"""L'adaptateur Stripe, sans réseau : la signature des webhooks est calculée comme Stripe."""

import json

import pytest
import stripe

from commercehub.modules.payment.domain.payment import (
    InvalidWebhookSignature,
    PaymentProviderUnavailable,
)
from commercehub.modules.payment.infrastructure.stripe_provider import StripePaymentProvider
from commercehub.shared.money import Money

SECRET = "whsec_test_commercehub"


def corps(event_type: str = "payment_intent.succeeded") -> str:
    return json.dumps(
        {
            "id": "evt_1",
            "object": "event",
            "type": event_type,
            "data": {
                "object": {
                    "id": "pi_1",
                    "object": "payment_intent",
                    "amount": 5980,
                    "amount_received": 5980,
                    "currency": "eur",
                }
            },
        }
    )


def signature(payload: str, secret: str = SECRET) -> str:
    entete: str = stripe.WebhookSignature.generate_signature_header(payload, secret)
    return entete


def test_un_webhook_signe_est_lu() -> None:
    payload = corps()

    evenement = StripePaymentProvider(None, SECRET).parse_webhook(
        payload.encode(), signature(payload)
    )

    assert (evenement.id, evenement.type, evenement.provider_ref) == (
        "evt_1",
        "payment_intent.succeeded",
        "pi_1",
    )
    assert evenement.amount_received == Money(5980, "EUR")


def test_un_evenement_hors_paiement_n_a_pas_de_montant() -> None:
    payload = corps("customer.created").replace('"payment_intent"', '"customer"')

    evenement = StripePaymentProvider(None, SECRET).parse_webhook(
        payload.encode(), signature(payload)
    )

    assert (evenement.type, evenement.provider_ref, evenement.amount_received) == (
        "customer.created",
        None,
        None,
    )


@pytest.mark.parametrize(
    "cas", ["corps modifié", "autre secret", "sans signature", "signature illisible"]
)
def test_une_signature_invalide_est_refusee(cas: str) -> None:
    payload = corps()
    entete: str | None = signature(payload)
    match cas:
        case "corps modifié":
            payload = payload.replace("5980", "1")
        case "autre secret":
            entete = signature(payload, "whsec_autre")
        case "sans signature":
            entete = None
        case "signature illisible":
            entete = "n'importe quoi"

    with pytest.raises(InvalidWebhookSignature):
        StripePaymentProvider(None, SECRET).parse_webhook(payload.encode(), entete)


def test_sans_cle_stripe_le_paiement_est_indisponible() -> None:
    fournisseur = StripePaymentProvider(None, None)

    with pytest.raises(PaymentProviderUnavailable, match="STRIPE_SECRET_KEY"):
        fournisseur.create_intent(Money(5980, "EUR"), idempotency_key="k", metadata={})
    with pytest.raises(PaymentProviderUnavailable, match="STRIPE_WEBHOOK_SECRET"):
        fournisseur.parse_webhook(b"{}", "t=1,v1=x")
