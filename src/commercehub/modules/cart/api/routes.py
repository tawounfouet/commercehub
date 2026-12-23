"""Routes de la vitrine pour le panier : ``/store/v1/carts`` (docs/interfaces.md, section 3).

L'unit of work et le catalogue sont fournis par ``entrypoints`` (``build_router``).
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Response, status
from pydantic import BaseModel, EmailStr, Field

from commercehub.modules.cart.application.carts import (
    CartUnitOfWork,
    Catalog,
    add_line,
    create_cart,
    get_cart,
    set_email,
)
from commercehub.modules.cart.domain.cart import MAX_QUANTITY, Cart, CartLine, CartNotFound
from commercehub.modules.cart.domain.ids import CartId
from commercehub.modules.catalog.public import ProductId, ProductNotSellable
from commercehub.shared.errors import InvalidRequest
from commercehub.shared.ids import InvalidId
from commercehub.shared.money import CURRENCIES, Money
from commercehub.shared.schemas import MoneyOut

PREFIX = "/store/v1/carts"


class CartIn(BaseModel):
    currency: str = Field(default="EUR", pattern="^[A-Z]{3}$", examples=["EUR"])


class CartPatchIn(BaseModel):
    """En N0, l'e-mail seul ; les adresses de livraison et de facturation arrivent en N2."""

    email: EmailStr = Field(examples=["client@example.com"])


class LineIn(BaseModel):
    product_id: str = Field(
        examples=["prod_01kcx5t7h0f8r3m2q9w4e6y1za"],
        description="En N0, le produit ; à partir de N1, ce sera ``variant_id``.",
    )
    quantity: int = Field(ge=1, le=MAX_QUANTITY, examples=[2])


class CartLineOut(BaseModel):
    id: str
    product_id: str
    title: str
    quantity: int
    unit_price: MoneyOut
    total: MoneyOut

    @classmethod
    def of(cls, line: CartLine) -> CartLineOut:
        return cls(
            id=str(line.id),
            product_id=str(line.product_id),
            title=line.product_title,
            quantity=line.quantity,
            unit_price=MoneyOut.of(line.unit_price),
            total=MoneyOut.of(line.total),
        )


class TotalsOut(BaseModel):
    subtotal: MoneyOut
    discount_total: MoneyOut
    tax_total: MoneyOut
    shipping_total: MoneyOut
    total: MoneyOut


class CartOut(BaseModel):
    id: str
    status: str
    currency: str
    email: str | None
    lines: list[CartLineOut]
    totals: TotalsOut

    @classmethod
    def of(cls, cart: Cart) -> CartOut:
        zero = MoneyOut.of(Money.zero(cart.currency))
        subtotal = MoneyOut.of(cart.subtotal)
        return cls(
            id=str(cart.id),
            status=cart.status.value,
            currency=cart.currency,
            email=cart.email,
            lines=[CartLineOut.of(line) for line in cart.lines],
            # N0 : ni remise, ni taxe, ni frais de port (N5 et N6)
            totals=TotalsOut(
                subtotal=subtotal,
                discount_total=zero,
                tax_total=zero,
                shipping_total=zero,
                total=subtotal,
            ),
        )


def parse_cart_id(cart_id: str) -> CartId:
    try:
        return CartId.parse(cart_id)
    except InvalidId as error:
        raise CartNotFound(f"Le panier {cart_id} n'existe pas.") from error


def build_router(
    get_uow: Callable[[], CartUnitOfWork], get_catalog: Callable[[], Catalog]
) -> APIRouter:
    router = APIRouter(prefix=PREFIX, tags=["store : panier"])
    Uow = Annotated[CartUnitOfWork, Depends(get_uow)]  # noqa: N806

    @router.post("", status_code=status.HTTP_201_CREATED, summary="Créer un panier")
    def post_cart(
        uow: Uow, response: Response, body: Annotated[CartIn | None, Body()] = None
    ) -> CartOut:
        currency = (body or CartIn()).currency
        if currency not in CURRENCIES:
            raise InvalidRequest(f"Devise non prise en charge : {currency}.", field="currency")
        cart = create_cart(uow, currency)
        response.headers["Location"] = f"{PREFIX}/{cart.id}"
        return CartOut.of(cart)

    @router.get("/{cart_id}", summary="Lire un panier et ses totaux")
    def read_cart(cart_id: str, uow: Uow) -> CartOut:
        return CartOut.of(get_cart(uow, parse_cart_id(cart_id)))

    @router.patch("/{cart_id}", summary="Renseigner l'e-mail de l'acheteur")
    def patch_cart(cart_id: str, body: CartPatchIn, uow: Uow) -> CartOut:
        return CartOut.of(set_email(uow, parse_cart_id(cart_id), body.email))

    @router.post(
        "/{cart_id}/lines",
        status_code=status.HTTP_201_CREATED,
        summary="Ajouter un produit au panier",
    )
    def post_line(
        cart_id: str,
        body: LineIn,
        uow: Uow,
        catalog: Annotated[Catalog, Depends(get_catalog)],
        response: Response,
    ) -> CartOut:
        try:
            product_id = ProductId.parse(body.product_id)
        except InvalidId as error:
            raise ProductNotSellable(f"Le produit {body.product_id} n'est pas en vente.") from error
        cart, line = add_line(uow, catalog, parse_cart_id(cart_id), product_id, body.quantity)
        response.headers["Location"] = f"{PREFIX}/{cart.id}/lines/{line.id}"
        return CartOut.of(cart)

    return router
