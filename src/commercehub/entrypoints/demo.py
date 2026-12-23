"""Outils de la démo de N0 : vérifier que tout est prêt, puis lire une commande.

- :func:`configuration_checks` et :func:`database_checks` répondent à « puis-je lancer
  l'achat ? » (``commercehub demo-check``) ;
- :func:`describe_order` montre où en est une commande, son paiement et les webhooks reçus
  (``commercehub order CH-000001``), en attendant ``GET /store/v1/orders/{id}`` en N2.
"""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

import sqlalchemy as sa
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Connection

from commercehub.modules.notification.application.emails import format_money
from commercehub.shared.config import Settings
from commercehub.shared.money import Money

ROOT = Path(__file__).resolve().parents[3]
STOREFRONT_ENV = ROOT / "storefront" / ".env.local"


class Level(StrEnum):
    OK = "OK"
    WARNING = "ATTENTION"
    FAILURE = "ÉCHEC"


@dataclass(frozen=True, slots=True)
class Check:
    level: Level
    subject: str
    detail: str


def _secret(value: object) -> str:
    getter = getattr(value, "get_secret_value", None)
    return str(getter()) if getter else ""


def configuration_checks(settings: Settings, storefront_env: Path = STOREFRONT_ENV) -> list[Check]:
    """Les clés de l'API et de la vitrine, sans réseau : présentes et en mode test."""
    checks: list[Check] = []
    secret = _secret(settings.stripe_secret_key)
    if secret.startswith(("sk_test_", "rk_test_")):
        checks.append(Check(Level.OK, "Stripe, clé secrète", "clé de test"))
    else:
        checks.append(
            Check(Level.FAILURE, "Stripe, clé secrète", "STRIPE_SECRET_KEY absente du fichier .env")
        )
    if _secret(settings.stripe_webhook_secret).startswith("whsec_"):
        checks.append(Check(Level.OK, "Stripe, webhooks", "secret de signature présent"))
    else:
        checks.append(
            Check(
                Level.FAILURE,
                "Stripe, webhooks",
                "STRIPE_WEBHOOK_SECRET absent : le recopier depuis « stripe listen »",
            )
        )
    if _secret(settings.resend_api_key):
        sender = settings.email_from
        if "onboarding@resend.dev" in sender:
            checks.append(
                Check(
                    Level.WARNING,
                    "E-mail",
                    "Resend avec l'expéditeur de test : n'envoie qu'à l'adresse du compte Resend",
                )
            )
        else:
            checks.append(Check(Level.OK, "E-mail", f"Resend, expéditeur {sender}"))
    else:
        checks.append(
            Check(Level.WARNING, "E-mail", "RESEND_API_KEY absente : l'e-mail ira dans le journal")
        )
    publishable = _read_env(storefront_env).get("STRIPE_PUBLISHABLE_KEY", "")
    if publishable.startswith("pk_test_"):
        checks.append(
            Check(Level.OK, "Vitrine", "clé publiable de test dans storefront/.env.local")
        )
    else:
        checks.append(
            Check(
                Level.FAILURE,
                "Vitrine",
                "STRIPE_PUBLISHABLE_KEY (pk_test_...) absente de storefront/.env.local",
            )
        )
    return checks


def _read_env(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        name, sep, value = line.partition("=")
        if sep and not name.strip().startswith("#"):
            values[name.strip()] = value.strip().strip("\"'")
    return values


def database_checks(connection: Connection) -> list[Check]:
    """La base : migrations à jour et catalogue de démonstration présent."""
    head = ScriptDirectory.from_config(Config(str(ROOT / "alembic.ini"))).get_current_head()
    current = connection.execute(sa.text("select version_num from alembic_version")).scalar()
    checks = [
        Check(Level.OK, "Base", f"migrations à jour ({head})")
        if current == head
        else Check(
            Level.FAILURE,
            "Base",
            f"migration {current} au lieu de {head} : lancer « uv run alembic upgrade head »",
        )
    ]
    if current == head:
        published = connection.execute(
            sa.text("select count(*) from catalog.product where status = 'published'")
        ).scalar_one()
        checks.append(
            Check(Level.OK, "Catalogue", f"{published} produit(s) publié(s)")
            if published
            else Check(
                Level.FAILURE,
                "Catalogue",
                "aucun produit : lancer « uv run commercehub seed-demo »",
            )
        )
    return checks


def describe_order(connection: Connection, number: str) -> str | None:
    """Une commande, ses lignes, son paiement et le dernier webhook Stripe reçu."""
    order = (
        connection.execute(
            sa.text(
                'select id, status, currency, total, email, placed_at from "order"."order" '
                "where number = :number"
            ),
            {"number": number},
        )
        .mappings()
        .first()
    )
    if order is None:
        return None
    currency = order["currency"].strip()
    lines = connection.execute(
        sa.text(
            'select product_title, quantity, unit_amount from "order".order_line '
            "where order_id = :id order by position"
        ),
        {"id": order["id"]},
    ).all()
    payment = (
        connection.execute(
            sa.text(
                "select status, captured_amount, provider_ref from payment.payment "
                "where order_id = :id"
            ),
            {"id": order["id"]},
        )
        .mappings()
        .first()
    )
    webhook = (
        connection.execute(
            sa.text(
                "select event_id, type, received_at from payment.processed_webhook "
                "order by received_at desc limit 1"
            )
        )
        .mappings()
        .first()
    )

    def money(amount: int) -> str:
        return format_money(Money(amount, currency))

    out = [
        f"Commande {number} : {order['status']}",
        f"  Passée le {order['placed_at']:%d/%m/%Y à %H:%M}, e-mail {order['email'] or '(aucun)'}",
        *(f"  - {title} x {qty} : {money(unit * qty)}" for title, qty, unit in lines),
        f"  Total TTC : {money(order['total'])}",
    ]
    if payment is None:
        out.append("Paiement : aucun")
    else:
        out.append(
            f"Paiement : {payment['status']}, {money(payment['captured_amount'])} encaissé "
            f"(Stripe {payment['provider_ref']})"
        )
    if webhook is not None:
        out.append(
            f"Dernier webhook reçu : {webhook['type']} ({webhook['event_id']}), "
            f"le {webhook['received_at']:%d/%m/%Y à %H:%M}"
        )
    return "\n".join(out)
