"""Ligne de commande ``commercehub``.

Exemples :
    uv run commercehub serve          # lance l'API en local, rechargement automatique
    uv run commercehub check-db       # vérifie la connexion à PostgreSQL
    uv run commercehub seed-demo      # insère les données de démonstration (sans doublon)
"""

import argparse
import sys

import uvicorn
from sqlalchemy import text

from commercehub.modules.catalog.infrastructure.demo import seed_demo_catalog
from commercehub.shared.config import get_settings
from commercehub.shared.db import get_engine


def serve(reload: bool) -> int:
    settings = get_settings()
    uvicorn.run(
        "commercehub.entrypoints.api:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=reload,
    )
    return 0


def check_db() -> int:
    with get_engine().connect() as connection:
        version = connection.execute(text("show server_version")).scalar_one()
        schemas = connection.execute(
            text(
                "select schema_name from information_schema.schemata "
                "where schema_name not like 'pg\\_%' and schema_name <> 'information_schema' "
                "order by schema_name"
            )
        ).scalars()
        print(f"PostgreSQL {version}")
        print("Schémas : " + ", ".join(schemas))
    return 0


def seed_demo() -> int:
    with get_engine().begin() as connection:
        inserted = seed_demo_catalog(connection)
    print(f"Catalogue : {inserted} produit(s) de démonstration inséré(s)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="commercehub", description="Outils de CommerceHub")
    commandes = parser.add_subparsers(dest="commande", required=True)
    serveur = commandes.add_parser("serve", help="Lancer l'API en local")
    serveur.add_argument(
        "--no-reload", action="store_true", help="Sans rechargement automatique du code"
    )
    commandes.add_parser("check-db", help="Vérifier la connexion à PostgreSQL")
    commandes.add_parser("seed-demo", help="Insérer les données de démonstration")

    arguments = parser.parse_args(argv)
    if arguments.commande == "serve":
        return serve(reload=not arguments.no_reload)
    if arguments.commande == "seed-demo":
        return seed_demo()
    return check_db()


if __name__ == "__main__":
    sys.exit(main())
