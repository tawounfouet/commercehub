"""Webhooks entrants de Stripe : ``POST /webhooks/stripe`` (docs/interfaces.md, section 7).

Pas de jeton : la signature de chaque requête est vérifiée sur le corps brut. Une signature
invalide répond 400 sans rien traiter ; un doublon ou un événement non géré répond 200, pour
que Stripe ne le renvoie pas indéfiniment.
"""

from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel

from commercehub.modules.payment.application.payments import (
    PaymentProvider,
    WebhookUnitOfWork,
    handle_provider_event,
)


class WebhookAck(BaseModel):
    received: Literal[True] = True
    outcome: str


def build_router(
    get_uow: Callable[[], WebhookUnitOfWork], get_provider: Callable[[], PaymentProvider]
) -> APIRouter:
    router = APIRouter(tags=["webhooks"])

    @router.post("/webhooks/stripe", summary="Événements envoyés par Stripe")
    async def stripe_webhook(
        request: Request,
        uow: Annotated[WebhookUnitOfWork, Depends(get_uow)],
        provider: Annotated[PaymentProvider, Depends(get_provider)],
        stripe_signature: Annotated[str | None, Header()] = None,
    ) -> WebhookAck:
        event = provider.parse_webhook(await request.body(), stripe_signature)
        return WebhookAck(outcome=handle_provider_event(uow, event).value)

    return router
