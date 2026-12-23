"""Stripe pour les tests d'intégration : intentions simulées, webhooks vérifiés pour de vrai.

Les intentions viennent du faux Stripe (pas de réseau en CI) ; la signature des webhooks est
vérifiée par le SDK officiel, avec un secret de test.
"""

import json

import stripe

from commercehub.modules.payment.application.payments import ProviderEvent
from commercehub.modules.payment.infrastructure.stripe_provider import StripePaymentProvider
from tests.fakes import FakeStripe

WEBHOOK_SECRET = "whsec_test_integration"


class StripeDeTest(FakeStripe):
    def __init__(self) -> None:
        super().__init__()
        self._verificateur = StripePaymentProvider(None, WEBHOOK_SECRET)

    def parse_webhook(self, payload: bytes, signature: str | None) -> ProviderEvent:
        return self._verificateur.parse_webhook(payload, signature)


def evenement_stripe(
    event_id: str, provider_ref: str, montant: int, event_type: str = "payment_intent.succeeded"
) -> str:
    return json.dumps(
        {
            "id": event_id,
            "object": "event",
            "type": event_type,
            "data": {
                "object": {
                    "id": provider_ref,
                    "object": "payment_intent",
                    "amount": montant,
                    "amount_received": montant,
                    "currency": "eur",
                }
            },
        }
    )


def signer(payload: str, secret: str = WEBHOOK_SECRET) -> str:
    entete: str = stripe.WebhookSignature.generate_signature_header(payload, secret)
    return entete
