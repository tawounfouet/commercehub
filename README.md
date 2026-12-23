# CommerceHub

[![CI](https://github.com/tawounfouet/commercehub/actions/workflows/ci.yml/badge.svg)](https://github.com/tawounfouet/commercehub/actions/workflows/ci.yml)

Moteur e-commerce headless reconstruit pas à pas, à la manière de [Saleor](https://github.com/saleor/saleor) et de [Medusa](https://github.com/medusajs/medusa). C'est un **projet d'apprentissage** : chaque primitive (catalogue, prix, panier, commande, paiement, stock, promotions, taxes, livraison, abonnements) est d'abord conçue seule, puis implémentée, testée, comparée aux deux références, et la décision est consignée dans un ADR.

Projet de [WebTech Solutions](https://github.com/tawounfouet), construit avec la méthode **WebTech Forge**.

## État

| Étape | État |
|---|---|
| Conception (feuille de route, architecture, modèle, contrats, écrans, design system) | Terminée le 19 décembre 2026 |
| N0 - Squelette : un produit, un panier, un paiement Stripe en test, un e-mail | Code livré le 23 décembre 2026 ; reste la démo d'achat réel et la protection de `main` ([jalon N0](https://github.com/tawounfouet/commercehub/milestone/1), [journal](docs/niveaux/N0.md)) |

## Ce que CommerceHub saura vendre

- Produits physiques, expédiés en colis
- Produits numériques : fichiers à télécharger, clés de licence, accès en ligne (cours sur LearnHub)
- Prestations sur rendez-vous
- Abonnements

## Pile technique

| Couche | Choix |
|---|---|
| Backend | Python 3.14, FastAPI, SQLAlchemy 2, Alembic, géré avec uv |
| Base de données | PostgreSQL 18, un schéma par module |
| Architecture | Monolithe modulaire, transactional outbox |
| Paiement | Stripe (carte, Apple Pay, Google Pay, PayPal, virement pour les prestations), Stripe Tax, Stripe Billing |
| E-mails, fichiers | Resend, Cloudflare R2 |
| Vitrine et back-office | Next.js et Tailwind, design system CommerceHub (WCAG 2.2 AA) |
| Hébergement | VPS Hetzner |

## Démarrer en local

Prérequis :
- [uv](https://docs.astral.sh/uv/), qui installe Python 3.14 si besoin ;
- PostgreSQL 18 installé sur la machine, hors Docker (feuille de route, section 3.2) :
  - macOS : `brew install postgresql@18`, puis `brew services start postgresql@18` ;
  - Ubuntu ou Debian : paquet `postgresql-18` du dépôt officiel [apt.postgresql.org](https://wiki.postgresql.org/wiki/Apt) ;
  - Windows : l'installeur de [postgresql.org](https://www.postgresql.org/download/windows/).

Première installation :

```bash
# 1. Base et utilisateur de développement
psql -U postgres -c "create role commercehub login password 'commercehub'"
psql -U postgres -c "create database commercehub owner commercehub"

# 2. Configuration locale (jamais commitée)
cp .env.example .env

# 3. Dépendances, vérifications avant commit, schémas des modules
uv sync
uv run pre-commit install
uv run alembic upgrade head
uv run commercehub check-db     # affiche la version de PostgreSQL et les schémas
uv run commercehub seed-demo    # produits de démonstration (fictifs, sans doublon)
uv run commercehub demo-check   # tout est-il prêt pour la démo d'achat ? (base, clés Stripe, Resend, vitrine)
uv run commercehub order CH-000001  # état d'une commande, de son paiement et du dernier webhook
```

La démo complète de N0 (achat de bout en bout, Stripe en mode test) est décrite dans [docs/niveaux/N0.md](docs/niveaux/N0.md#démo).

Lancer l'API, sur http://127.0.0.1:8000 (documentation interactive sur `/docs`) :

```bash
uv run commercehub serve
```

Le catalogue de démonstration est alors servi par `GET /store/v1/products` et `GET /store/v1/products/t-shirt-coton-bio`.

### Paiement Stripe en mode test

Il faut un compte Stripe et la [CLI Stripe](https://docs.stripe.com/stripe-cli). Les clés de test (`sk_test_...`) sont dans le tableau de bord, en mode test. L'application refuse de démarrer avec une clé live hors production.

1. Dans `.env`, renseigner `STRIPE_SECRET_KEY` avec la clé `sk_test_...`.
2. Rediriger les webhooks de Stripe vers l'API locale. La commande affiche le secret de signature `whsec_...`, à mettre dans `STRIPE_WEBHOOK_SECRET`, puis relancer l'API :

   ```bash
   stripe listen --forward-to localhost:8000/webhooks/stripe
   ```

3. Créer un panier, y ajouter le t-shirt, puis valider le panier (la clé d'idempotence est obligatoire) :

   ```bash
   curl -s -X POST localhost:8000/store/v1/carts/<cart_id>/complete -H "Idempotency-Key: $(uuidgen)"
   ```

   La commande est `pending_payment` et la réponse contient le `client_secret`.
4. Confirmer le paiement avec une carte de test, sans vitrine (elle arrive avec l'issue #11). Prendre l'identifiant `pi_...` en tête du `client_secret` :

   ```bash
   stripe payment_intents confirm pi_... --payment-method pm_card_visa
   ```

5. `stripe listen` relaie `payment_intent.succeeded` : la commande passe à `paid`. Rejouer l'événement (`stripe events resend evt_...`) ne change plus rien.

La commande ne devient `paid` que par ce webhook signé, jamais sur la réponse du navigateur.

Avant de valider le panier, il faut lui donner l'e-mail de l'acheteur, destinataire de la confirmation : `PATCH /store/v1/carts/<cart_id>` avec `{"email": "vous@example.com"}`.

### E-mail de confirmation avec Resend

Quand la commande passe à `paid`, la confirmation part à l'e-mail du panier : numéro de commande, produits, total TTC.

- **Sans clé** (`RESEND_API_KEY` vide) : rien n'est envoyé, l'e-mail est écrit dans le journal de l'API.
- **Avec une clé de [Resend](https://resend.com)** : l'expéditeur par défaut, `onboarding@resend.dev`, n'envoie qu'à l'adresse du compte Resend. C'est donc cette adresse qu'il faut mettre sur le panier pour recevoir l'e-mail. Pour écrire à n'importe qui, vérifier un domaine dans Resend puis renseigner `EMAIL_FROM`, par exemple `CommerceHub <commandes@votre-domaine.fr>`.

L'e-mail part après l'enregistrement du paiement : s'il échoue, le paiement reste enregistré et l'échec est journalisé. Rejouer le webhook ne renvoie pas l'e-mail.

Nouvelle migration : `uv run alembic revision -m "verbe et objet"`, puis l'écrire à la main. Une migration ne touche que le schéma d'un module, sans clé étrangère vers un autre schéma.

Vérifications (les mêmes que la CI GitHub Actions, qui tourne sur chaque pull request et sur `main`) :

```bash
uv run pytest              # tests (ceux d'intégration ont besoin de DATABASE_URL)
uv run ruff check .        # lint
uv run ruff format .       # formatage
uv run mypy                # typage strict
uv run lint-imports        # frontières des modules
```

## Vitrine (Next.js)

La vitrine est dans `storefront/` : Next.js, Tailwind et les tokens du design system (docs/design-system.md). Elle parle à l'API par le serveur Next.js ; le navigateur ne contacte que la vitrine et Stripe.

```bash
cd storefront
npm install
cp .env.example .env.local   # COMMERCEHUB_API_URL et STRIPE_PUBLISHABLE_KEY (pk_test_...)
npm run dev                  # http://localhost:3000, avec l'API lancée à côté
```

- **Tokens** : `styles/tokens.json` est la source ; `npm run tokens` régénère `styles/tokens.css`. Ne jamais modifier `tokens.css` à la main (la CI le vérifie).
- **Thème** : il suit le réglage du système (clair ou sombre), sans bouton.
- **Accessibilité** : `npm run build && npm run test:a11y` parcourt V1 à V5 avec axe-core (WCAG A et AA), en clair, en sombre et sur mobile, contre une API simulée (`tests/mock-api.mjs`).
- **Paiement** : la carte se saisit dans le Payment Element de Stripe ; pour essayer, la carte de test `4242 4242 4242 4242`, une date future, n'importe quel code. La commande ne passe à « payée » qu'à la réception du webhook (voir « Paiement Stripe en mode test »).

## Organisation du code

```
src/commercehub/
  entrypoints/    application FastAPI, ligne de commande (plus tard, worker d'outbox)
  modules/        un dossier par module : domain/, application/, infrastructure/, api/, public.py
  shared/         primitives partagées : configuration, accès à la base, puis Money, identifiants, outbox...
migrations/       Alembic : une histoire unique, un schéma PostgreSQL par module
```

Trois règles, vérifiées par import-linter (voir [architecture, sections 8 et 9](docs/architecture.md)) :

1. `entrypoints` dépend de `modules`, qui dépend de `shared` ; jamais l'inverse.
2. Un module n'importe un autre module que par son `public.py`.
3. Dans un module, `api` et `infrastructure` dépendent de `application`, qui dépend de `domain`.

## Documentation

| Document | Contenu |
|---|---|
| [Feuille de route](docs/feuille-de-route.md) | Quoi construire et dans quel ordre : niveaux N0 à N9, critères de fin |
| [Architecture](docs/architecture.md) | Le système, ses flux, le découpage en modules |
| [Modélisation](docs/modelisation.md) | Entités, ERD, cycles de vie, invariants |
| [Interfaces](docs/interfaces.md) | API REST, interfaces des modules, événements, webhooks |
| [Écrans](docs/ecrans.md) | Parcours et maquettes basse fidélité |
| [Design system](docs/design-system.md) | Couleurs, typographie, composants, accessibilité |
| [ADR](docs/adr/) | Une décision par fichier |
| [Journaux de niveau](docs/niveaux/) | Ce qui a été livré, appris et laissé de côté à chaque niveau |

## Méthode WebTech Forge

Pour chaque primitive :

1. Modéliser seul
2. Implémenter le minimum
3. Tester les invariants
4. Lire Saleor et Medusa
5. Écrire l'ADR, puis refactorer

Le détail est dans la [feuille de route](docs/feuille-de-route.md), section 2.

## Contribuer, même seul

- Le travail est suivi dans les [issues](https://github.com/tawounfouet/commercehub/issues), un [jalon par niveau](https://github.com/tawounfouet/commercehub/milestones) et un projet GitHub. Chaque pull request ferme son issue avec `Closes #<numéro>`.
- Une branche courte par élément de travail, fusionnée dans `main` par pull request quand la CI est verte.
- Aucun secret dans le dépôt : copier `.env.example` en `.env`, qui n'est jamais commité.

## Licence

[MIT](LICENSE)
