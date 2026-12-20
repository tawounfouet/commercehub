# CommerceHub

Moteur e-commerce headless reconstruit pas à pas, à la manière de [Saleor](https://github.com/saleor/saleor) et de [Medusa](https://github.com/medusajs/medusa). C'est un **projet d'apprentissage** : chaque primitive (catalogue, prix, panier, commande, paiement, stock, promotions, taxes, livraison, abonnements) est d'abord conçue seule, puis implémentée, testée, comparée aux deux références, et la décision est consignée dans un ADR.

Projet de [WebTech Solutions](https://github.com/tawounfouet), construit avec la méthode **WebTech Forge**.

## État

| Étape | État |
|---|---|
| Conception (feuille de route, architecture, modèle, contrats, écrans, design system) | Terminée le 19 décembre 2026 |
| N0 - Squelette : un produit, un panier, un paiement Stripe en test, un e-mail | À démarrer |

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
