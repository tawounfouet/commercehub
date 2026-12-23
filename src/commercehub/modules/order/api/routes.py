"""Validation du panier : ``POST /store/v1/carts/{cart_id}/complete``.

La route vit dans le module order : c'est lui qui crée la commande, pilote le panier via
``cart.public`` et demande l'intention de paiement via ``payment.public``
(docs/interfaces.md, sections 3.3 et 5.2).
"""

from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, status
from pydantic import BaseModel

from commercehub.modules.cart.public import CartId, CartNotFound
from commercehub.modules.order.application.checkout import CheckoutUnitOfWork, place_order
from commercehub.modules.order.domain.order import Order
from commercehub.shared.ids import InvalidId
from commercehub.shared.schemas import MoneyOut


class OrderSummaryOut(BaseModel):
    id: str
    number: str
    status: str
    total: MoneyOut

    @classmethod
    def of(cls, order: Order) -> OrderSummaryOut:
        return cls(
            id=str(order.id),
            number=order.number,
            status=order.status.value,
            total=MoneyOut.of(order.total),
        )


class PaymentOut(BaseModel):
    """De quoi confirmer le paiement avec Stripe.js. La commande ne passe à ``paid`` qu'à la
    réception du webhook de Stripe, jamais sur la réponse du navigateur."""

    provider: Literal["stripe"] = "stripe"
    client_secret: str


class CompletionOut(BaseModel):
    order: OrderSummaryOut
    payment: PaymentOut


def build_router(get_uow: Callable[[], CheckoutUnitOfWork]) -> APIRouter:
    router = APIRouter(prefix="/store/v1/carts", tags=["store : panier"])

    @router.post(
        "/{cart_id}/complete",
        status_code=status.HTTP_201_CREATED,
        summary="Valider le panier : crée la commande et l'intention de paiement",
    )
    def complete(
        cart_id: str,
        uow: Annotated[CheckoutUnitOfWork, Depends(get_uow)],
        idempotency_key: Annotated[
            str,
            Header(
                alias="Idempotency-Key",
                min_length=1,
                max_length=255,
                description="Obligatoire : la même clé rejoue la commande déjà créée.",
            ),
        ],
    ) -> CompletionOut:
        try:
            parsed = CartId.parse(cart_id)
        except InvalidId as error:
            raise CartNotFound(f"Le panier {cart_id} n'existe pas.") from error
        checkout = place_order(uow, parsed, idempotency_key)
        return CompletionOut(
            order=OrderSummaryOut.of(checkout.order),
            payment=PaymentOut(client_secret=checkout.payment.client_secret),
        )

    return router
