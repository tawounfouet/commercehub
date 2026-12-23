"""Validation du panier : ``POST /store/v1/carts/{cart_id}/complete``.

La route vit dans le module order : c'est lui qui crée la commande et qui pilote le panier
via ``cart.public`` (docs/interfaces.md, section 5.2).
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, status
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


class CompletionOut(BaseModel):
    """En N0, la commande seule ; l'intention de paiement Stripe s'ajoute avec l'issue #9."""

    order: OrderSummaryOut


def build_router(get_uow: Callable[[], CheckoutUnitOfWork]) -> APIRouter:
    router = APIRouter(prefix="/store/v1/carts", tags=["store : panier"])

    @router.post(
        "/{cart_id}/complete",
        status_code=status.HTTP_201_CREATED,
        summary="Valider le panier : crée la commande en attente de paiement",
    )
    def complete(
        cart_id: str, uow: Annotated[CheckoutUnitOfWork, Depends(get_uow)]
    ) -> CompletionOut:
        try:
            parsed = CartId.parse(cart_id)
        except InvalidId as error:
            raise CartNotFound(f"Le panier {cart_id} n'existe pas.") from error
        return CompletionOut(order=OrderSummaryOut.of(place_order(uow, parsed)))

    return router
