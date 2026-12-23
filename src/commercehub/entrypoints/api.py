"""Application FastAPI : assemble les routes des modules et leurs dépendances.

Lancement en local : ``uv run commercehub serve``
"""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from commercehub.entrypoints import problems
from commercehub.entrypoints.wiring import (
    EmailFromSettings,
    SqlCartUnitOfWork,
    SqlCheckoutUnitOfWork,
    SqlWebhookUnitOfWork,
    StripeFromSettings,
)
from commercehub.modules.cart.api.routes import build_router as cart_router
from commercehub.modules.cart.application.carts import CartUnitOfWork, Catalog
from commercehub.modules.catalog.api.routes import build_router as catalog_router
from commercehub.modules.catalog.application.products import ProductRepository
from commercehub.modules.catalog.infrastructure.repository import SqlProductRepository
from commercehub.modules.catalog.public import CatalogService
from commercehub.modules.notification.public import EmailSender, NotificationService
from commercehub.modules.order.api.routes import build_router as order_router
from commercehub.modules.order.application.checkout import CheckoutUnitOfWork
from commercehub.modules.payment.api.routes import build_router as payment_router
from commercehub.modules.payment.application.payments import PaymentProvider, WebhookUnitOfWork
from commercehub.shared.db import EngineSource, get_engine


class Health(BaseModel):
    """Réponse de ``GET /health``."""

    status: Literal["ok"]


def create_app(
    engine: EngineSource = get_engine,
    payment_provider: PaymentProvider | None = None,
    email_sender: EmailSender | None = None,
) -> FastAPI:
    """Construit l'application.

    ``engine`` est le moteur SQLAlchemy, ou la fonction qui le crée : par défaut celle de
    ``shared.db``, appelée seulement à la première requête qui lit la base.
    ``payment_provider`` remplace Stripe, dans les tests ; par défaut, Stripe avec les clés de
    la configuration, lues au premier paiement. ``email_sender`` remplace Resend de la même
    façon.
    """
    app = FastAPI(title="CommerceHub", version="0.0.1")
    problems.install(app)

    @app.get("/health", tags=["exploitation"])
    def health() -> Health:
        """Indique que l'API répond. Ne vérifie pas encore la base de données."""
        return Health(status="ok")

    products = SqlProductRepository(engine)
    catalog = CatalogService(products)

    def product_repository() -> ProductRepository:
        return products

    def catalog_service() -> Catalog:
        return catalog

    def cart_uow() -> CartUnitOfWork:
        return SqlCartUnitOfWork(engine)  # un unit of work neuf par requête

    provider: PaymentProvider = payment_provider or StripeFromSettings()

    def checkout_uow() -> CheckoutUnitOfWork:
        return SqlCheckoutUnitOfWork(engine, provider)

    notifications = NotificationService(email_sender or EmailFromSettings())

    def webhook_uow() -> WebhookUnitOfWork:
        return SqlWebhookUnitOfWork(engine, notifications)

    def payment_provider_dependency() -> PaymentProvider:
        return provider

    app.include_router(catalog_router(product_repository))
    app.include_router(cart_router(cart_uow, catalog_service))
    app.include_router(order_router(checkout_uow))
    app.include_router(payment_router(webhook_uow, payment_provider_dependency))
    return app


app = create_app()
