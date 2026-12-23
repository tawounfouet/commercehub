"""Adaptateur Stripe : intentions de paiement et webhooks signés.

La version de l'API Stripe est celle que fige le SDK installé (``uv.lock``) : changer de
version, c'est mettre à jour le SDK, relire le changelog de Stripe et refaire les tests.
"""

import stripe

from commercehub.modules.payment.application.payments import ProviderEvent, ProviderIntent
from commercehub.modules.payment.domain.payment import (
    InvalidWebhookSignature,
    PaymentProviderUnavailable,
)
from commercehub.shared.money import Money

API_VERSION = stripe.api_version
PAYMENT_METHOD_TYPES = ("card",)
"""N0 : la carte, avec Apple Pay et Google Pay quand l'appareil les accepte. PayPal en N3,
virement en N6 (docs/interfaces.md, section 14)."""


class StripePaymentProvider:
    """Implémente ``PaymentProvider`` avec le SDK officiel."""

    def __init__(self, secret_key: str | None, webhook_secret: str | None) -> None:
        self._client = stripe.StripeClient(secret_key) if secret_key else None
        self._webhook_secret = webhook_secret

    def create_intent(
        self, amount: Money, *, idempotency_key: str, metadata: dict[str, str]
    ) -> ProviderIntent:
        client = self._require_client()
        try:
            intent = client.v1.payment_intents.create(
                params={
                    "amount": amount.amount,
                    "currency": amount.currency.lower(),
                    "allowed_payment_method_types": list(PAYMENT_METHOD_TYPES),
                    "metadata": metadata,
                },
                options={"idempotency_key": idempotency_key},
            )
        except stripe.StripeError as error:
            raise PaymentProviderUnavailable(
                f"Stripe a refusé ou n'a pas répondu : {error}"
            ) from error
        return self._to_intent(intent)

    def retrieve_intent(self, provider_ref: str) -> ProviderIntent:
        client = self._require_client()
        try:
            intent = client.v1.payment_intents.retrieve(provider_ref)
        except stripe.StripeError as error:
            raise PaymentProviderUnavailable(
                f"Stripe a refusé ou n'a pas répondu : {error}"
            ) from error
        return self._to_intent(intent)

    def parse_webhook(self, payload: bytes, signature: str | None) -> ProviderEvent:
        if not self._webhook_secret:
            raise PaymentProviderUnavailable("STRIPE_WEBHOOK_SECRET n'est pas configuré.")
        try:
            event = stripe.Webhook.construct_event(payload, signature, self._webhook_secret)
        except (stripe.SignatureVerificationError, ValueError) as error:
            raise InvalidWebhookSignature("Signature Stripe invalide ou absente.") from error
        return to_provider_event(event)

    def _require_client(self) -> stripe.StripeClient:
        if self._client is None:
            raise PaymentProviderUnavailable("STRIPE_SECRET_KEY n'est pas configurée.")
        return self._client

    @staticmethod
    def _to_intent(intent: stripe.PaymentIntent) -> ProviderIntent:
        if intent.client_secret is None:
            raise PaymentProviderUnavailable("Stripe n'a pas renvoyé de client_secret.")
        return ProviderIntent(
            provider_ref=intent.id,
            client_secret=intent.client_secret,
            amount=Money(intent.amount, intent.currency.upper()),
        )


def to_provider_event(event: stripe.Event) -> ProviderEvent:
    """Réduit un événement Stripe à ce que CommerceHub traite."""
    if event.type.startswith("payment_intent."):
        intent = event.data.object
        return ProviderEvent(
            id=event.id,
            type=event.type,
            provider_ref=intent["id"],
            amount_received=Money(intent["amount_received"], intent["currency"].upper()),
        )
    return ProviderEvent(id=event.id, type=event.type)
