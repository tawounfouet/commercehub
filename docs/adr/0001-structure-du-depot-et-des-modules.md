# ADR 0001 - Structure du dépôt et des modules

- Statut : proposé (accepté à la fusion de la pull request)
- Date : 2026-12-20
- Niveau : N0
- Versions lues : Saleor `main` au 18 décembre 2026 (3.24.0-a.0, commit `32422bc`), Medusa `develop` au 18 décembre 2026 (2.25.0, commit `2f8579b`)
- Issue : #4

## Contexte
CommerceHub doit apprendre à découper un domaine e-commerce en modules aux frontières nettes, sans payer tout de suite le coût d'un système distribué (déploiements multiples, réseau, cohérence à distance). Il faut décider de l'unité de déploiement, du découpage du code, de la façon dont les modules se parlent et de l'organisation des migrations.

## Ce que j'avais conçu (étapes 1 et 2)
Décrit dans docs/architecture.md (sections 6 à 10), implémenté par #1 et #3 :
- un **monolithe modulaire** : un seul déploiement FastAPI, des modules dans `src/commercehub/modules/` ;
- chaque module possède **son schéma PostgreSQL** ; aucune clé étrangère entre schémas, les références se font par identifiant ;
- chaque module a quatre couches (`domain`, `application`, `infrastructure`, `api`) et un **`public.py`**, seul point d'entrée pour les autres modules ;
- trois contrats **import-linter** vérifiés en CI : `entrypoints` → `modules` → `shared` ; un module n'importe un autre module que par son `public.py` ; dans un module, `api` et `infrastructure` → `application` → `domain` ;
- les échanges asynchrones passeront par des événements de domaine et une outbox (N3) ;
- **une seule histoire de migrations Alembic** pour tout le monolithe, chaque migration ne touchant que le schéma d'un module.

## Ce que font Saleor et Medusa (étape 4)

**Saleor** : un monolithe Django découpé en **applications par domaine** (`saleor/order`, `saleor/checkout`, `saleor/payment`, `saleor/product`, `saleor/warehouse`...), avec la couche GraphQL à part (`saleor/graphql/<app>`).
- Une seule base, des **clés étrangères entre applications** : la commande pointe directement vers l'utilisateur, les adresses, le canal, la méthode de livraison et la classe de taxe (`saleor/order/models.py`).
- Les applications s'importent librement : `saleor/order/models.py` importe `saleor.payment.models.Payment`.
- Chaque application a ses migrations Django.
- Le modèle est riche et les requêtes peuvent joindre plusieurs domaines, au prix d'un couplage fort : changer une application oblige souvent à en toucher d'autres.

**Medusa v2** : des **modules isolés** dans `packages/modules/<module>` (cart, order, payment, pricing, product, inventory...), chacun avec ses `models`, ses `services` et ses **propres migrations** (`packages/modules/cart/src/migrations`).
- Aucun module ne connaît les tables d'un autre. Les relations entre modules sont **déclarées comme des liens** (`packages/modules/link-modules/src/definitions`, par exemple `cart-payment-collection`), stockés dans des tables de liaison.
- Les opérations qui traversent plusieurs modules sont des **workflows** dans `packages/core/core-flows` (par exemple `add-shipping-method-to-cart`), avec compensation en cas d'échec.
- Les modules tournent dans le même processus par défaut, mais l'isolement permet de les remplacer ou de les déployer à part.

**Différences avec ma conception** :
- Sur l'isolement des données, je suis du côté de Medusa : un schéma par module, pas de clé étrangère entre modules. Saleor fait l'inverse.
- Medusa fait respecter les frontières par son framework (conteneur de modules, liens, workflows) ; je les fais respecter par les règles d'imports et la revue, avec des appels Python directs vers le `public.py`.
- Medusa garde des migrations par module ; j'ai une seule histoire.
- Les relations entre modules : Medusa a des tables de liaison génériques ; je garde un identifiant dans le module qui en a besoin (la ligne de commande garde l'identifiant de la variante et une copie de ses données).
- Les opérations sur plusieurs modules : Medusa a un moteur de workflows ; je commence par des services d'application et des événements via l'outbox.

## Décision
- **Monolithe modulaire**, isolement des données à la manière de Medusa, mais **sans framework de modules** : des paquets Python, un `public.py` par module, des contrats import-linter en CI. C'est le moyen le plus direct d'apprendre ce que les frameworks cachent.
- **Pas de tables de liaison génériques** : la référence vit dans le module qui en a besoin, avec une copie des données utiles au moment des faits (prix, nom, TVA), ce qu'impose de toute façon l'historique des commandes.
- **Pas de moteur de workflows en N0** : services d'application, puis outbox en N3. Un moteur (ou des sagas écrites à la main) sera étudié quand une opération devra se compenser sur plusieurs modules, au plus tard avec la réservation de stock (N4).
- **Une seule histoire de migrations pour l'instant**, une migration ne touchant qu'un schéma. À revoir en N2, quand plusieurs modules auront des tables : si les migrations de modules différents se gênent (conflits de têtes, ordre imposé), passer à une branche Alembic par module, comme Medusa sépare ses migrations.

## Conséquences
- Facile : un seul déploiement et un seul processus à déboguer ; les frontières sont visibles dans le code et vérifiées automatiquement ; extraire un module plus tard reste possible puisqu'il n'y a ni table partagée ni clé étrangère entre schémas.
- Difficile : pas de jointure SQL entre modules, il faut composer les vues dans les services ou des modèles de lecture (N9) ; les copies de données entre modules demandent de décider qui fait foi.
- Dette acceptée : les règles d'imports ne voient que les imports Python. Une requête SQL écrite à la main vers le schéma d'un autre module passerait inaperçue ; à surveiller en revue, et un test pourra vérifier plus tard que chaque module n'utilise que son schéma.

## Ce que j'ai appris
À compléter par Thomas après relecture.
