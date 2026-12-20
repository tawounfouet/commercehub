# CommerceHub - Feuille de route

> Reconstruire un moteur e-commerce équivalent à Saleor et Medusa, pour apprendre les primitives du domaine en les concevant soi-même.
> Méthode de construction : **WebTech Forge**, la méthode de conception de WebTech Solutions (on devient forgeron en forgeant).

---

## Sommaire

1. [Vision et objectifs](#1-vision-et-objectifs)
2. [La méthode WebTech Forge](#2-la-méthode-webtech-forge)
3. [Stack et socle technique](#3-stack-et-socle-technique)
4. [Architecture cible](#4-architecture-cible)
5. [Progression par niveaux (N0 à N9)](#5-progression-par-niveaux-n0-à-n9)
6. [Pratiques transverses](#6-pratiques-transverses)
7. [Volet data et analytique](#7-volet-data-et-analytique)
8. [Trois règles pour ne pas s'enliser](#8-trois-règles-pour-ne-pas-senliser)
9. [Lectures de référence](#9-lectures-de-référence)
10. [Modèles de documents](#10-modèles-de-documents)
11. [Questions ouvertes](#11-questions-ouvertes)
12. [Glossaire](#12-glossaire)

---

## 1. Vision et objectifs

### 1.1 Pourquoi ce projet

CommerceHub n'a pas pour but de vendre quoi que ce soit. C'est un **projet d'apprentissage** : reconstruire, du plus simple au plus avancé, l'équivalent d'un moteur e-commerce headless comme Saleor (Python/Django, GraphQL) ou Medusa (Node.js/TypeScript, modulaire).

Le principe est que la maîtrise vient en faisant et en concevant. Lire le code d'un moteur existant apprend comment il marche. Le reconstruire après avoir dû trancher soi-même chaque décision apprend **pourquoi** il est conçu ainsi.

### 1.2 Objectifs

- **Comprendre les primitives du e-commerce** : catalogue, prix, panier, commande, paiement, stock, promotions, taxes, expédition, retours, multi-canal.
- **Pratiquer la conception logicielle et système**, des cas simples aux cas avancés : modélisation de domaine, machines à états, concurrence, cohérence transactionnelle, événements, sagas, CQRS, extensibilité.
- **Construire un jugement de conception** documenté : chaque décision est tracée dans un ADR, avec ce qui a été prévu, ce que font Saleor et Medusa, et ce qui est retenu.
- **Produire un portfolio** lisible : un dépôt propre, des démos par niveau, des ADR et des notes d'apprentissage.

### 1.3 Ce qui est hors périmètre (au départ)

- Une vitrine soignée : un front minimal suffit jusqu'à N2.
- La mise en production commerciale, la conformité RGPD complète et la PCI-DSS (le paiement passe par Stripe, aucune donnée de carte ne transite par CommerceHub).
- La haute disponibilité multi-région : elle n'arrive qu'en N9, si l'envie est là.

### 1.4 Les références

| Référence | Rôle dans le projet |
|---|---|
| **Saleor** | Corrigé principal côté Python. Modèle riche (canaux, entrepôts, allocations, transactions), API GraphQL, apps et webhooks. |
| **Medusa (v2)** | Corrigé côté architecture modulaire : modules isolés, liens entre modules, workflows avec compensation. |
| **Vendure, Sylius, Shopware** | Lectures ponctuelles quand un sujet précis le mérite (par exemple les promotions ou le B2B). |

Les deux codes évoluent vite : avant chaque étape de comparaison, vérifier la version courante du dépôt et noter la version lue dans l'ADR.

### 1.5 Conventions de nommage

| Usage | Forme | Exemples |
|---|---|---|
| Textes (documents, Whiteboard, présentations) | Nom en clair, avec majuscules et espaces | CommerceHub, WebTech Forge, WebTech Solutions |
| Identifiants techniques (dépôt, package, domaine, organisation GitHub, hashtag) | Minuscules, sans espace, avec ou sans trait d'union | `commercehub`, `webtechforge`, `webtech-forge` |

### 1.6 Ce que CommerceHub sait vendre

| Type de produit | Exemples | Livraison | Niveau |
|---|---|---|---|
| Physique | Vêtements, accessoires, box | Colis expédié | N0 (simple), N6 |
| Numérique : fichier à télécharger | E-books, modèles, logiciels | Lien de téléchargement signé et limité | N6 |
| Numérique : clé de licence | Licences logicielles | Clé attribuée à l'achat | N6 |
| Numérique : accès en ligne | Cours en ligne, par exemple sur LearnHub | Ouverture d'un accès, avec durée éventuelle | N6 |
| Service | Consultation, accompagnement, installation | Rendez-vous ou prestation planifiée | N6 |
| Abonnement (mode de vente, pour tous les types) | Box mensuelle, accès annuel, prestation récurrente | Renouvellement automatique à chaque période | N6b |

Le détail du modèle est dans modelisation.md, section 5.

---

## 2. La méthode WebTech Forge

### 2.1 La boucle, pour chaque primitive

```
 1. Modéliser seul  ->  2. Implémenter le minimum  ->  3. Tester les invariants
        ^                                                        |
        |                                                        v
 5. Écrire l'ADR, refactorer  <-------------------  4. Lire Saleor et Medusa
```

| Étape | Ce qu'on fait | Ce qu'on produit |
|---|---|---|
| **1. Modéliser seul** | Sans rien lire, lister les entités, leurs relations, les invariants et les états possibles. Papier, diagramme ou Whiteboard. | Un schéma et une liste d'invariants. |
| **2. Implémenter le minimum** | Coder juste ce qu'il faut pour respecter les invariants et faire passer le cas nominal. | Code, migration, endpoints. |
| **3. Tester les invariants** | Écrire des tests qui cherchent à casser les invariants : cas limites, concurrence, tests property-based. | Une suite de tests verte. |
| **4. Lire Saleor et Medusa** | Lire les modèles, migrations, services et tests équivalents. Noter les différences avec sa propre conception. | Des notes de comparaison. |
| **5. Écrire l'ADR, refactorer** | Décider ce qu'on garde, ce qu'on change et pourquoi. Refactorer en conséquence. | Un ADR et un commit de refactoring. |

### 2.2 Pourquoi l'étape 5 compte le plus

L'étape 5 est celle qui fait l'érudit : elle transforme du code écrit en **jugement de conception**. Sans elle, on accumule du code. Avec elle, on accumule des raisons, réutilisables dans tout autre domaine.

### 2.3 Discipline de la boucle

- Ne jamais lire le corrigé avant d'avoir modélisé et implémenté sa propre version, même imparfaite.
- Accepter de se tromper : un écart avec Saleor ou Medusa n'est pas forcément une erreur, il peut refléter un contexte différent. L'ADR le dit.
- Limiter la boucle dans le temps : si une primitive dépasse le temps prévu, livrer une version simplifiée et noter la dette dans l'ADR.

---

## 3. Stack et socle technique

Le socle reprend les choix de LearnHub pour se concentrer sur le domaine e-commerce, pas sur l'outillage.

### 3.1 Applicatif

| Couche | Choix | Remarques |
|---|---|---|
| Langage | Python 3.14 | Typage strict (mypy ou pyright). 3.14 pour `uuid.uuid7()` dans la bibliothèque standard (identifiants, décision du 19 décembre 2026). |
| API | FastAPI | REST d'abord. GraphQL possible en N8 pour comparer avec Saleor. |
| Accès aux données | SQLAlchemy 2.x + Alembic | Mapping explicite : le domaine ne dépend pas de l'ORM (voir le document d'architecture, section 9). |
| Base de données | PostgreSQL 18 | Un schéma par module. 18 pour la fonction native `uuidv7()`. |
| Tâches asynchrones | Worker simple lisant l'outbox (N3), puis file dédiée si besoin | Éviter Celery tant que ce n'est pas nécessaire, pour comprendre ce qu'il apporte. |
| Paiement | Stripe (mode test), Stripe Tax | PaymentIntent, webhooks signés. |
| E-mails | Resend | E-mails transactionnels (confirmation de commande, expédition). |
| Fichiers | Stockage objet type S3 (Cloudflare R2) | Images produits. |
| Front | Minimal jusqu'à N2, puis vitrine Next.js simple | Le front n'est pas le sujet. |
| Gestion de projet Python | uv | Comme LearnHub. |

### 3.2 Environnements

| Environnement | Usage | Base de données |
|---|---|---|
| **dev** | Local, hors Docker : PostgreSQL installé localement, backend via `uv run`, front via `npm run` | PostgreSQL local |
| **preview** | Aperçus par branche | À définir (Neon par exemple) |
| **recette** | Validation avant production | Neon |
| **prod** (facultatif) | Démo publique | PostgreSQL auto-géré sur VPS Hetzner |

Règle reprise de LearnHub : **finir et tester en local avant de passer en recette**. Les sujets d'infrastructure ne doivent pas freiner l'apprentissage du domaine.

### 3.3 Infrastructure

- Dossier `infra/` avec Terraform (provisionnement) et Ansible (déploiement), réutilisé depuis LearnHub.
- CI : lint, typage, tests (unitaires, intégration sur un vrai PostgreSQL), migrations vérifiées.

### 3.4 Dépôt et suivi du travail

| Élément | Choix | État au 20 décembre 2026 |
|---|---|---|
| Dépôt | GitHub, [tawounfouet/commercehub](https://github.com/tawounfouet/commercehub), **public**, branche principale `main` | Documents de conception poussés le 19 décembre |
| Suivi du travail | Issues et jalons du dépôt, regroupés dans un projet GitHub (GitHub Projects) | Jalon N0 et ses 12 issues créés le 20 décembre ; projet à créer |
| CI | GitHub Actions | À écrire en N0 |

**Organisation dans GitHub** (choisie le 20 décembre 2026, à la place d'Azure Boards)
- Un jalon par niveau (N0 à N9, N6b), une issue par primitive ou par ADR, des cases à cocher dans l'issue pour le détail.
- Des labels par niveau (`N0`...) et par nature (`adr`, `infra`, `backend`, `vitrine`, `docs`).
- Un projet GitHub regroupe les issues en tableau (À faire, En cours, Fait), alimenté automatiquement par les issues du dépôt.
- Chaque pull request ferme son issue avec `Closes #<numéro>` ; les commits peuvent citer `#<numéro>`.
- Une branche courte par élément de travail (`n0/panier-une-ligne`, par exemple), fusionnée dans `main` par pull request, même en travaillant seul : la CI tourne avant chaque fusion et l'historique garde le lien avec l'élément de travail.
- `main` protégée : fusion seulement si la CI est verte.

**Ce qu'impose un dépôt public**
- Aucun secret dans le dépôt, même de test : `.env` dans `.gitignore`, un `.env.example` sans valeurs, les clés Stripe de test dans les secrets de GitHub Actions.
- Vérifier que l'analyse des secrets et la protection à l'envoi (*secret scanning*, *push protection*) sont actives, et activer Dependabot.
- Choisir une licence avant le premier commit de code (question ouverte, section 11).
- Les données de démonstration restent fictives : aucune vraie adresse, aucun vrai client.

**Premiers commits (début de N0)**
1. `README.md` (le projet en quelques lignes et le lien vers la feuille de route), `LICENSE`, `.gitignore` pour Python et Node.
2. `docs/` avec les six documents de conception (feuille de route, architecture, modélisation, interfaces, écrans, design system) et `docs/adr/` avec le modèle d'ADR (section 10.1).
3. Le squelette du dépôt décrit dans architecture.md, section 10, avec `pyproject.toml` géré par uv, pre-commit et import-linter.
4. La CI : lint, typage, tests, migrations vérifiées, sur PostgreSQL 18.
5. Les ADR 0001 à 0003, puis la première tranche verticale.

---

## 4. Architecture cible

L'architecture détaillée fait l'objet d'un document séparé : **architecture.md** (dans le dépôt : `docs/architecture.md`). Il contient les schémas en ASCII et en Mermaid. Le modèle de domaine (entités, ERD, cycles de vie) est dans **modelisation.md** (`docs/modelisation.md`), les contrats (API, interfaces des modules, événements, webhooks) dans **interfaces.md** (`docs/interfaces.md`), les écrans dans **ecrans.md** (`docs/ecrans.md`), et l'identité visuelle et les composants dans **design-system.md** (`docs/design-system.md`).

En résumé :

- **Un backend headless** en FastAPI sur un VPS Hetzner, exposant une API publique, une API admin et des webhooks entrants (Stripe).
- **Un monolithe modulaire** : un module par domaine (catalog, pricing, cart, order, payment, customer, inventory, promotion, tax, fulfillment, entitlement, booking, subscription, notification, channel, extension), chacun avec son schéma PostgreSQL et une interface publique.
- **Des événements de domaine** publiés via une transactional outbox et un worker, qui alimentent les e-mails (Resend), les webhooks sortants (N8), le volet data et la recherche (N9).
- **Des services externes** : Stripe, Stripe Tax, Stripe Billing (N6b), Cloudflare R2, Resend ; LearnHub pour les accès en ligne (N6).
- **Une préparation comptable sans module comptable** : les faits financiers (factures, avoirs, TVA par ligne, commissions, virements) sont enregistrés pour qu'un logiciel comptable puisse s'y brancher plus tard (section 13 du document d'architecture).

| Sujet | Section du document d'architecture |
|---|---|
| Vue d'ensemble du système | 1 |
| Composants et responsabilités | 2 |
| Flux principaux (achat, outbox, stock) | 3 |
| Déploiement et environnements | 4 |
| Évolution de l'architecture par niveau | 5 |
| Monolithe modulaire et liste des modules | 6 et 7 |
| Règles de dépendance | 8 |
| Structure d'un module et du dépôt | 9 et 10 |
| Primitives partagées (Money, outbox, unit of work) | 11 |
| Préparation comptable | 13 |
| Modèle de domaine | Document séparé : modelisation.md |
| Contrats (API, événements, webhooks) | Document séparé : interfaces.md |
| Écrans et parcours utilisateur | Document séparé : ecrans.md |
| Design system (couleurs, typographie, composants, accessibilité) | Document séparé : design-system.md |

---

## 5. Progression par niveaux (N0 à N9)

Chaque niveau suit la méthode WebTech Forge et se termine par **une démo et au moins un ADR**. Les niveaux s'enchaînent : N0, N1, N2, N3, N4, puis N5, N6, N6b, N7, N8, N9. Le niveau N6b (abonnements) a été ajouté après coup, sans renuméroter les suivants.

Pour chaque niveau : objectif, primitives, concepts de conception, invariants à tester, points à étudier dans les références, et critères de fin.

---

### N0 - Squelette (commencer ici)

**Objectif** : une tranche verticale de bout en bout. Un produit existe, on l'achète, on le paie, on reçoit un e-mail.

**Primitives**
- Un produit avec un prix (sans variantes).
- Un panier avec une ligne.
- Une commande créée au checkout.
- Un paiement Stripe en mode test.
- Un e-mail de confirmation via Resend.

**Concepts de conception**
- Tranche verticale (walking skeleton) : toutes les couches existent, chacune au minimum.
- Structure des modules et règles de dépendance dès le premier jour.
- Type `Money` posé dès le départ.
- CI et environnement dev local opérationnels.

**Invariants à tester**
- Le total de la commande est égal au prix du produit multiplié par la quantité.
- Une commande n'est marquée payée qu'après confirmation de Stripe.

**À étudier dans les références**
- Le parcours minimal d'achat dans les vitrines d'exemple de Saleor et de Medusa.

**Critères de fin**
- [ ] Dépôt initialisé (section 3.4) : README, licence, `.gitignore`, documents de conception dans `docs/`, `main` protégée.
- [ ] Achat complet en local, Stripe en mode test, e-mail reçu.
- [ ] CI verte (lint, typage, tests).
- [ ] ADR 0001 (structure du dépôt et des modules) et ADR 0002 (représentation de Money).
- [ ] ADR 0003 (identifiants : UUID v7 en base, préfixe de type dans l'API).

---

### N1 - Catalogue

**Objectif** : modéliser un catalogue réaliste.

**Primitives**
- Produit, variante (la vraie unité vendable, avec son SKU).
- Options (taille, couleur) et combinaison d'options par variante.
- Attributs (caractéristiques descriptives ou filtrables).
- Catégories (arborescence) et collections (regroupements manuels).
- Médias (images sur R2).
- Statut de publication (brouillon, publié, archivé).
- Type de produit (physique, numérique, service) et mode de livraison de chaque variante : les champs existent dès N1, la logique de livraison arrive en N6.

**Concepts de conception**
- Modélisation produit / variante : où vit le prix, où vit le stock.
- Attributs dynamiques : modèle EAV contre colonnes JSONB. Comparer les performances de requêtes et la validation.
- Arbres en SQL : liste d'adjacence, chemin matérialisé (`ltree`), ensembles imbriqués.
- Slugs, unicité, gestion des traductions (à anticiper sans forcément l'implémenter).

**Invariants à tester**
- Deux variantes d'un même produit n'ont jamais la même combinaison d'options.
- Un SKU est unique.
- Une catégorie ne peut pas être son propre ancêtre.

**À étudier dans les références**
- Saleor : types de produits, attributs, variantes.
- Medusa v2 : module Product (options, variantes, catégories, collections).

**Critères de fin**
- [ ] API d'administration du catalogue et API de lecture publique.
- [ ] Jeu de données de démonstration (seed) réaliste.
- [ ] ADR : modèle des attributs (EAV ou JSONB) et représentation des catégories.
- [ ] Préparation comptable (section 6.7) : nature de revenu (`revenue_category`) sur chaque variante, sans code comptable.

---

### N2 - Panier et checkout

**Objectif** : un panier robuste et un tunnel de checkout clair.

**Primitives**
- Panier invité et panier client, fusion à la connexion.
- Lignes de panier, quantités.
- Prix figé à l'ajout ou recalculé au checkout (à trancher).
- Adresses de livraison et de facturation, e-mail. L'adresse de livraison ne sera exigée que si le panier contient un colis (prévu dès N2, utile à partir de N6).
- Étapes du checkout et validation de complétude.
- Module `customer` : comptes, adresses enregistrées.

**Concepts de conception**
- Cycle de vie d'un agrégat (le panier) et frontière de cohérence.
- Idempotence des opérations (ajout de ligne rejoué, double clic sur « payer »).
- Expiration des paniers abandonnés.
- Snapshot de données : ce que le panier copie du catalogue et ce qu'il référence.

**Invariants à tester**
- Une quantité est toujours strictement positive.
- Le total du panier est toujours égal à la somme des lignes.
- La conversion panier vers commande est atomique et ne se produit qu'une fois.

**À étudier dans les références**
- Saleor : le modèle Checkout et sa conversion en Order.
- Medusa v2 : module Cart et workflow de complétion du panier.

**Critères de fin**
- [ ] Vitrine Next.js minimale : liste de produits, fiche, panier, checkout.
- [ ] Tests d'idempotence sur l'ajout au panier et la complétion.
- [ ] ADR : politique de prix (figé ou recalculé) et fusion des paniers.
- [ ] Accessibilité (section 6.8) : tests axe-core dans la CI sans violation WCAG A ou AA, parcours d'achat complet au clavier, erreurs du checkout annoncées.

---

### N3 - Commande et paiement

**Objectif** : des commandes et des paiements fiables, même quand le réseau ou Stripe se comportent mal.

**Primitives**
- Machine à états de la commande (par exemple : brouillon, en attente de paiement, payée, en préparation, expédiée, terminée, annulée).
- Statuts de paiement : autorisé, capturé, partiellement remboursé, remboursé, échoué.
- Autorisation puis capture différée, ou capture immédiate.
- Remboursement total et partiel.
- Historique des événements d'une commande (journal d'audit).

**Concepts de conception**
- Machines à états explicites : transitions autorisées, gardes, effets.
- Webhooks Stripe : vérification de signature, rejeu, désordre d'arrivée, déduplication.
- Clés d'idempotence vers Stripe.
- Transactional outbox : écrire en base et publier l'événement sans perte ni double effet.
- Commande et paiement comme deux agrégats distincts, synchronisés par événements.

**Invariants à tester**
- Une transition non autorisée est toujours refusée.
- Le total remboursé ne dépasse jamais le total capturé.
- Un même webhook rejoué n'a aucun effet supplémentaire.
- Aucun événement n'est perdu si le processus s'arrête entre l'écriture et la publication.

**À étudier dans les références**
- Saleor : statuts de commande, API de transactions de paiement.
- Medusa v2 : module Order, module Payment (collections de paiement, sessions).

**Critères de fin**
- [ ] Worker d'outbox opérationnel.
- [ ] Tests de rejeu et de désordre des webhooks.
- [ ] Diagramme de la machine à états dans `docs/`.
- [ ] ADR : machine à états de commande, stratégie d'outbox, découplage commande / paiement.
- [ ] Préparation comptable (section 6.7) : nature de revenu copiée sur la ligne de commande ; brut, commission et net enregistrés pour chaque paiement et remboursement.
- [ ] Moyens de paiement (section 6.9) : Apple Pay, Google Pay et PayPal actifs dans Stripe ; moyen et portefeuille enregistrés sur chaque paiement ; un paiement de test réussi avec chaque moyen.

---

### N4 - Stock

**Objectif** : ne jamais survendre, même sous forte concurrence.

**Primitives**
- Entrepôts.
- Niveau de stock par variante et par entrepôt (quantité physique, quantité réservée, quantité disponible).
- Réservations au checkout ou au paiement, avec expiration.
- Mouvements de stock (entrées, sorties, ajustements) traçables.
- Politique de rupture (refus, précommande, vente sans stock).

**Concepts de conception**
- Concurrence : verrou pessimiste (`SELECT ... FOR UPDATE`), verrou optimiste (colonne de version), contraintes SQL (`CHECK`).
- Niveaux d'isolation PostgreSQL et anomalies associées.
- Réservation contre décrément direct : avantages et pièges.
- Choix de l'entrepôt d'allocation.

**Invariants à tester**
- La quantité disponible n'est jamais négative.
- Sous N achats simultanés de la dernière unité, une seule commande réussit.
- Une réservation expirée libère le stock.

**À étudier dans les références**
- Saleor : entrepôts, stocks et allocations.
- Medusa v2 : module Inventory (niveaux de stock, réservations).
- *Architecture Patterns with Python* : tout le fil rouge du livre porte sur l'allocation de stock.

**Critères de fin**
- [ ] Test de charge concurrent (par exemple 100 achats simultanés) sans survente.
- [ ] Comparatif mesuré verrou pessimiste contre optimiste.
- [ ] ADR : stratégie de réservation et de verrouillage.

---

### N5 - Prix, promotions, taxes

**Objectif** : calculer un prix final juste, explicable et reproductible.

**Primitives**
- Listes de prix (par groupe de clients, par période, par quantité).
- Promotions : pourcentage, montant fixe, livraison offerte, « X achetés, Y offert ».
- Codes promo, limites d'usage, cumul ou exclusivité.
- Taxes via Stripe Tax, prix affichés TTC.
- Règles d'arrondi (par ligne ou sur le total) et répartition d'une remise globale sur les lignes.

**Concepts de conception**
- Moteur de règles : représentation des conditions et des actions, ordre d'application.
- Calcul pur et déterministe : mêmes entrées, même résultat, avec une explication du calcul.
- Property-based testing (Hypothesis) pour les montants.
- Séparation entre prix de base, ajustements et taxes.

**Invariants à tester**
- Un total n'est jamais négatif.
- La somme des remises réparties sur les lignes est égale à la remise globale, au centime près.
- Le calcul est stable : recalculer ne change pas le résultat.

**À étudier dans les références**
- Saleor : promotions et règles de remise, gestion des taxes.
- Medusa v2 : modules Pricing (price sets, règles de prix), Promotion et Tax.

**Critères de fin**
- [ ] Suite Hypothesis sur les calculs de montants.
- [ ] Détail du calcul visible pour chaque commande (traçabilité).
- [ ] ADR : modèle des promotions, ordre d'application, politique d'arrondi.
- [ ] Conformité fiscale (section 6.6) : `tax_code` sur chaque produit, pays retenu pour la TVA et preuves enregistrés sur la commande, indicateur du seuil de 10 000 €, couverture réelle de Stripe Tax vérifiée.
- [ ] Préparation comptable (section 6.7) : TVA figée ligne par ligne, factures et avoirs à numérotation continue, profil fiscal de l'acheteur, virements Stripe rapprochés, export `sales-facts`.

---

### N6 - Expédition, livraison numérique et prestations

**Objectif** : gérer la vie de la commande après le paiement, pour chaque type de produit, y compris quand ça se passe mal.

**Primitives**
- Colis : méthodes et options de livraison, frais de port, expéditions partielles, suivi, retours, échanges, remboursements partiels liés aux retours, remise en stock.
- Numérique (module `entitlement`) : fichiers privés sur R2 et liens de téléchargement signés et limités, stock de clés de licence, accès en ligne avec durée (adaptateur LearnHub), révocation en cas de remboursement.
- Prestations (module `booking`) : offres de service (durée, lieu, délai), créneaux et capacité, rendez-vous (demandé, confirmé, réalisé, annulé, absent).
- Checkout adapté : adresse seulement s'il y a un colis, accord exprès du client pour le numérique et les prestations.

**Concepts de conception**
- Sagas : un processus métier qui traverse plusieurs modules (commande, stock, paiement, notification).
- Compensation : annuler proprement les étapes déjà faites quand une étape échoue.
- Orchestration contre chorégraphie : ici, chaque module de livraison écoute `order.paid` et ne traite que son mode de livraison.
- Polymorphisme de la livraison sans module central : ajouter un type de produit ne doit pas modifier la commande.
- Sécurité des contenus : liens signés à durée de vie courte, chiffrement des clés de licence.
- Capacité partagée et concurrence sur les créneaux (même problème que le stock, sous une autre forme).
- Intégration avec un système tiers (LearnHub) : contrat, idempotence, gestion des échecs.

**Invariants à tester**
- On ne peut pas expédier plus que la quantité commandée, ni retourner plus que la quantité expédiée.
- Un échec de remboursement déclenche la compensation prévue.
- Une clé de licence n'est attribuée qu'une seule fois, et on ne vend pas de clé qui n'existe pas.
- Un accès révoqué ou expiré ne permet plus de télécharger.
- Un créneau n'est jamais réservé au-delà de sa capacité.
- Aucun accès ni rendez-vous n'est créé avant la confirmation du paiement.

**À étudier dans les références**
- Medusa v2 : workflows et étapes de compensation, module Fulfillment, produits sans expédition.
- Saleor : expéditions (fulfillments), retours, produits numériques (contenu numérique et URL de téléchargement).

**Critères de fin**
- [ ] Une saga de retour complète, avec scénario d'échec et compensation testés.
- [ ] Achat d'un e-book, d'une clé de licence, d'un accès à un cours et d'une prestation, chacun livré après le webhook de paiement.
- [ ] Remboursement qui révoque l'accès et annule le rendez-vous.
- [ ] ADR : orchestration ou chorégraphie, livraison par mode de livraison, intégration LearnHub.
- [ ] Conformité juridique (section 6.6) : choix entre accès immédiat avec renonciation et accès différé de 14 jours, accord enregistré avec la version du texte, e-mail de confirmation, textes juridiques versionnés.
- [ ] Préparation comptable (section 6.7) : frais de port en lignes facturées, date où chaque vente est acquise et période de service.
- [ ] Moyens de paiement (section 6.9) : virement pour un panier avec prestation, créneau retenu puis converti à la réception des fonds ; expiration, virement partiel et excédent testés.

---

### N6b - Abonnements récurrents

**Objectif** : vendre n'importe quel type de produit en abonnement, et gérer proprement chaque renouvellement.

**Primitives**
- Plans d'abonnement par variante : fréquence, période d'essai, prix récurrent.
- Souscription au checkout avec enregistrement du moyen de paiement.
- Cycles de facturation, commande de renouvellement à chaque cycle payé, prolongation des accès.
- Impayés (`past_due`), relances, résiliation immédiate ou en fin de période, pause et reprise.
- Espace client « Mes abonnements » et suivi dans le back-office.

**Concepts de conception**
- Temps et périodes : bornes de période, fuseaux horaires, horloge injectable pour tester les renouvellements.
- Système externe comme source de vérité de la facturation (Stripe Billing) et synchronisation par webhooks idempotents.
- Machine à états de l'abonnement et effets sur les accès.
- Réutiliser le chemin de livraison existant (commande de renouvellement) plutôt que d'en créer un second.

**Invariants à tester**
- Une facture Stripe rejouée ne crée qu'un seul cycle et une seule commande de renouvellement.
- Un abonnement résilié en fin de période garde ses accès jusqu'à la fin de la période payée, pas au-delà.
- Un cycle impayé ne prolonge aucun accès.

**À étudier dans les références**
- Stripe Billing : abonnements, factures, relances.
- Medusa et Saleor : comment chacun aborde (ou délègue) les abonnements, à vérifier dans leurs versions actuelles.

**Critères de fin**
- [ ] Abonnement mensuel à un accès en ligne et à une box physique, renouvelés en accéléré avec l'horloge de test.
- [ ] Scénario d'impayé puis de régularisation, et scénario de résiliation en fin de période.
- [ ] ADR : Stripe Billing comme source de vérité, paniers mixtes ou dédiés.
- [ ] Préparation comptable (section 6.7) : période de service renseignée sur chaque ligne de renouvellement ; choix de l'émetteur de la facture légale (CommerceHub ou Stripe) consigné dans l'ADR.
- [ ] Moyens de paiement (section 6.9) : abonnement payé par carte et par PayPal ; virement jamais proposé pour un abonnement.

---

### N7 - Multi-canal

**Objectif** : une même plateforme qui sert plusieurs canaux de vente.

**Primitives**
- Canaux (par exemple : boutique France, boutique international, B2B).
- Devise par canal, prix par canal.
- Disponibilité des produits par canal.
- Entrepôts rattachés aux canaux.

**Concepts de conception**
- Multi-tenancy et contexte de requête (le canal traverse toutes les couches).
- Configuration contre code : ce qui doit être paramétrable sans déploiement.
- Impact transverse d'un nouveau concept sur des modules existants (un bon test de l'architecture).

**Invariants à tester**
- Un produit non publié sur un canal n'est jamais vendable sur ce canal.
- Une commande est toujours dans la devise de son canal.

**À étudier dans les références**
- Saleor : le modèle de canaux, central dans sa conception.
- Medusa v2 : canaux de vente (sales channels) et régions.

**Critères de fin**
- [ ] Deux canaux de démonstration avec devises différentes.
- [ ] ADR : modèle de canal et propagation du contexte.

---

### N8 - Extensibilité

**Objectif** : permettre à d'autres d'étendre CommerceHub sans modifier son cœur.

**Primitives**
- Webhooks sortants (abonnements, signature, rejeu, journal de livraison).
- Système de plugins ou de modules tiers.
- Apps tierces avec permissions (à la manière des apps Saleor).
- API publique versionnée, éventuellement GraphQL en complément de REST.

**Concepts de conception**
- Points d'extension : hooks, événements, ports et adaptateurs.
- Contrats d'API, versionnement, dépréciation.
- Sécurité des extensions : permissions, isolation, limites de débit.

**Invariants à tester**
- Un webhook en échec est rejoué selon la politique prévue, puis marqué en erreur.
- Une app n'accède qu'aux ressources autorisées par ses permissions.

**À étudier dans les références**
- Saleor : apps, webhooks, API GraphQL.
- Medusa v2 : modules personnalisés, liens de modules, abonnés aux événements.

**Critères de fin**
- [ ] Une extension de démonstration (par exemple un connecteur vers un outil externe).
- [ ] Préparation comptable (section 6.7) : EXTERNAL_REF, et un connecteur comptable d'exemple qui produit les écritures à partir des événements financiers.
- [ ] ADR : modèle d'extension et politique de versionnement.

---

### N9 - Avancé

**Objectif** : explorer les sujets de grande échelle et de systèmes distribués.

**Pistes (au choix, pas toutes obligatoires)**
- **CQRS** : modèles de lecture dédiés (recherche, listes, tableaux de bord).
- **Recherche** : index plein texte et facettes (Meilisearch ou OpenSearch), synchronisé par événements.
- **Event sourcing** de la commande : reconstruire l'état à partir des événements.
- **Marketplace multi-vendeurs** : plusieurs vendeurs, paiements répartis (Stripe Connect), commissions.
- **Extraction d'un module** en service séparé, avec les problèmes que cela crée.
- **Performance et scalabilité** : cache, réplicas en lecture, tests de charge.
- **Observabilité** : logs structurés, métriques, traces distribuées (OpenTelemetry).

**Invariants à tester**
- Les modèles de lecture finissent toujours par rattraper les écritures (cohérence à terme mesurée).
- L'état reconstruit par event sourcing est identique à l'état stocké.

**À étudier dans les références**
- *Designing Data-Intensive Applications* pour les fondations théoriques.
- Les choix de Saleor et Medusa en matière de recherche et de mise à l'échelle.

**Critères de fin**
- [ ] Au moins deux pistes menées jusqu'à une démo.
- [ ] ADR pour chaque piste explorée, y compris celles abandonnées.

---

## 6. Pratiques transverses

### 6.1 Tests

| Type | Usage | Outils |
|---|---|---|
| Unitaires | Domaine pur (entités, value objects, calculs) | pytest |
| Intégration | Repositories, migrations, API, sur un vrai PostgreSQL | pytest, base de test dédiée |
| Property-based | Montants, promotions, machines à états | Hypothesis |
| Concurrence | Stock, idempotence, outbox | pytest + exécution parallèle |
| Contrat | Webhooks Stripe, webhooks sortants | Fixtures d'événements réels |
| Bout en bout | Parcours d'achat complet | Playwright (à partir de N2) |

### 6.2 Qualité

- Ruff (lint et formatage), mypy ou pyright en mode strict.
- pre-commit.
- import-linter pour faire respecter les frontières de modules.
- Revue de son propre code avant chaque fusion, en relisant l'ADR associé.

### 6.3 Sécurité

- Vérification systématique des signatures de webhooks.
- Secrets hors du dépôt (variables d'environnement, gestionnaire de secrets).
- Aucune donnée de carte bancaire stockée : tout passe par Stripe.
- Authentification et autorisation séparées pour l'API d'administration et l'API publique.

### 6.4 Observabilité

- Logs structurés (JSON) avec identifiant de corrélation par requête et par commande.
- Métriques de base dès N3 (commandes créées, paiements échoués, retard de l'outbox).

### 6.5 Documentation

- `docs/architecture.md` : le document d'architecture, mis à jour dans le même commit que chaque ADR qui le modifie.
- `docs/modelisation.md` : le modèle de domaine (entités, ERD, contraintes), mis à jour avec chaque ADR qui le modifie.
- `docs/interfaces.md` : les contrats (API REST, interfaces des modules, événements, webhooks), avec `docs/openapi/` et `docs/events/` qui font foi une fois le code écrit.
- `docs/ecrans.md` : les écrans, les parcours utilisateur et les maquettes basse fidélité.
- `docs/design-system.md` : l'identité visuelle, les tokens et les composants, avec le lien vers les maquettes haute fidélité.
- `docs/adr/` : une décision par fichier, numérotée.
- `docs/niveaux/` : un journal par niveau (ce qui a été fait, appris, laissé de côté).
- `docs/comparaisons/` : notes de lecture de Saleor et Medusa, avec la version lue.

### 6.6 Conformité fiscale et juridique

CommerceHub reste un projet d'apprentissage : tant qu'il ne vend rien à de vrais clients, ces points ne créent pas d'obligation. Mais ils sont **conçus dès maintenant**, pour que le modèle et les parcours soient justes, puis **validés par des professionnels** avant toute vente réelle.

**TVA (N5, complétée en N6)**

- [ ] Chaque produit porte un `tax_code` qui reflète sa nature : bien physique, service électronique (e-book, logiciel, accès en ligne automatisé), prestation de service, formation avec intervenant.
- [ ] La commande enregistre le pays retenu pour la TVA (`tax_country`) et ses preuves (`tax_evidence` : pays de facturation, pays de la carte, adresse IP).
- [ ] Un indicateur suit le chiffre d'affaires annuel hors taxes des services électroniques et ventes à distance vendus à des particuliers d'autres pays de l'UE, par rapport au seuil de 10 000 € (année en cours et année précédente).
- [ ] Le calcul s'appuie sur Stripe Tax ; ce qu'il couvre réellement (codes fiscaux, taux par pays, suivi des seuils) est vérifié et noté dans un ADR.
- [ ] **À valider par un expert-comptable** : le régime de TVA de WebTech Solutions (franchise en base ou non), la catégorie fiscale de chaque type de produit, les preuves de localisation à conserver, le recours au guichet unique (OSS).

**Droit de rétractation (N6, N6b)**

- [ ] Au checkout d'un panier numérique ou de prestation, deux choix : accès immédiat (case non pré-cochée réunissant la demande d'exécution immédiate et la reconnaissance de la perte du droit de rétractation) ou accès différé à la fin du délai de 14 jours.
- [ ] L'accord est enregistré dans ORDER_CONSENT avec le type, la version exacte du texte affiché et l'heure.
- [ ] L'e-mail de confirmation reprend l'accord donné (support durable), et l'heure d'envoi est enregistrée.
- [ ] Sans accord, l'accès numérique est créé en `pending` puis activé automatiquement à la fin du délai ; une prestation ne commence pas avant la fin du délai.
- [ ] Les textes (renonciation, conditions d'abonnement, CGV) sont stockés et versionnés dans LEGAL_TEXT, jamais écrits en dur dans le code.
- [ ] **À valider par un avocat ou un juriste en droit de la consommation** : les libellés, les CGV et les conditions d'abonnement, sur la base de la rédaction actuelle du Code de la consommation (plusieurs articles ont été modifiés en 2026).


### 6.7 Préparation comptable

CommerceHub n'aura pas de module comptable. Mais chaque niveau enregistre les faits financiers avec assez de détail pour qu'un logiciel comptable ou un futur module puisse s'y brancher sans refonte (voir architecture.md, section 13 ; modelisation.md, section 11 ; interfaces.md, section 13).

**N1 - Catalogue**

- [ ] Chaque variante porte une nature de revenu neutre (`revenue_category`), sans aucun code comptable.

**N3 - Commande et paiement**

- [ ] La ligne de commande copie la nature de revenu au moment de l'achat.
- [ ] Chaque paiement et chaque remboursement enregistrent le brut, la commission Stripe et le net (BALANCE_TRANSACTION) ; `payment.settled` est publié.

**N5 - Prix, promotions, taxes**

- [ ] La TVA est enregistrée ligne par ligne (pays, régime, taux, base, montant), arrondie par ligne puis figée ; la somme est égale au `tax_total` de la commande.
- [ ] Les factures et les avoirs sont émis, immuables, avec une numérotation continue sans trou ; un test de concurrence le prouve (deux émissions simultanées, deux numéros consécutifs).
- [ ] Le profil fiscal de l'acheteur (particulier ou entreprise, numéro de TVA, SIREN) est copié sur la facture à l'émission.
- [ ] Les virements Stripe sont enregistrés et rapprochés de leurs balance transactions.
- [ ] `invoice.issued`, `credit_note.issued` et `payout.paid` sont publiés avec un payload autosuffisant, validé par son JSON Schema.
- [ ] L'export `sales-facts` permet de refaire les totaux de TVA d'un mois par pays et par taux.

**N6 et N6b - Livraison et abonnements**

- [ ] Les frais de port deviennent des lignes facturées à part (ORDER_CHARGE).
- [ ] Chaque ligne porte la date où la vente est acquise (expédition, activation de l'accès, prestation réalisée) et, si besoin, sa période de service ; `order.revenue_recognized` est publié.

**N8 - Extensibilité**

- [ ] EXTERNAL_REF permet à un connecteur de suivre ce qu'il a déjà synchronisé.
- [ ] Démonstration : un connecteur d'exemple, hors des modules, lit les événements financiers et produit les écritures du tableau de modelisation.md, section 11.1.

**Test d'acceptation global** : pour une période donnée, un connecteur doit pouvoir produire toutes les écritures des ventes, des encaissements et des virements à partir des seules données de CommerceHub, sans saisie manuelle.

- [ ] **À valider par un expert-comptable** : les natures de revenu, le traitement des frais de port, des remises et des paiements reçus avant livraison, le format des factures (mentions obligatoires, facturation électronique) et la durée de conservation.

### 6.8 Accessibilité

Objectif : **WCAG 2.2 niveau AA**, vérifié avec le **RGAA** (le référentiel français) avant toute vente réelle. Depuis le 28 juin 2025, la directive européenne sur l'accessibilité (European Accessibility Act) couvre le commerce électronique ; les micro-entreprises qui fournissent des services en sont exemptées, mais un marchand plus grand qui utiliserait CommerceHub serait concerné. CommerceHub vise donc la conformité dès la conception. Les règles détaillées sont dans le brand book du design system (section « Accessibilité »).

**N2 - Panier et checkout**

- [ ] Tests automatiques d'accessibilité (axe-core avec Playwright) sur chaque écran de la vitrine, dans la CI ; un écran avec une violation WCAG A ou AA bloque la fusion.
- [ ] Parcours d'achat complet au clavier seul : lien « Aller au contenu », ordre de tabulation logique, focus toujours visible, aucun piège.
- [ ] Formulaires du checkout : libellés reliés, `autocomplete`, erreurs annoncées sous les champs et récapitulatif en haut à l'envoi.

**N3 à N6b - Commande, stock, prix, livraison, abonnements**

- [ ] Changements d'état annoncés sans déplacer le focus : ajout au panier, paiement confirmé, code promo refusé, créneau indisponible.
- [ ] Boutons indisponibles pour une raison métier (rupture, abonnement non actif) atteignables au clavier, avec leur raison annoncée.
- [ ] Délai de réservation du stock au checkout : prévenir avant l'expiration et proposer de prolonger.
- [ ] Parcours d'achat testé avec un lecteur d'écran (NVDA sous Windows, VoiceOver sous macOS) à chaque niveau qui touche la vitrine.

**Back-office (N1, puis chaque niveau)**

- [ ] Mêmes règles que la vitrine : tableaux avec en-têtes et lien vers le détail, formulaires accessibles, tests automatiques dans la CI.

**Avant toute vente réelle**

- [ ] Zoom à 200 % et affichage à 320px de large sans perte de contenu ni défilement horizontal (hors tableaux de données).
- [ ] Audit RGAA des écrans du parcours d'achat, puis déclaration d'accessibilité publiée sur la vitrine.
- [ ] **À vérifier** : la situation de WebTech Solutions et des marchands utilisateurs au regard de l'exemption des micro-entreprises.

### 6.9 Moyens de paiement

Décision du 19 décembre 2026 : **Stripe reste le seul prestataire de paiement** ; PayPal et le virement sont des moyens activés dans Stripe, pas des intégrations séparées. Un seul flux de webhooks et un seul rapprochement, ce qui garde valables les primitives de la section 6.7.

| Moyen | Pour quels produits | Confirmation | Niveau |
|---|---|---|---|
| Carte bancaire | Tous | Immédiate | N0 |
| Apple Pay, Google Pay | Tous, sur les appareils qui les acceptent | Immédiate | N3 |
| PayPal (traité par Stripe) | Tous, abonnements compris | Immédiate | N3 |
| Virement bancaire du client (IBAN virtuel Stripe) | Paniers qui contiennent une prestation | 1 à 3 jours ouvrés | N6 |

**Règles du virement**
1. Proposé seulement si le panier contient une prestation, sans abonnement, et si le créneau commence dans 5 jours ou plus.
2. Le créneau est retenu 3 jours ouvrés, puis libéré si les fonds ne sont pas arrivés ; la commande reste en attente de paiement et le client reçoit les coordonnées par e-mail.
3. Dans un panier mixte, toute la commande attend le virement : rien n'est livré ni ouvert avant la réception des fonds, et le checkout le dit.
4. Un virement incomplet laisse la commande en attente avec une demande de complément ; un excédent est remboursé ou gardé en avoir.

**À anticiper** : l'activation de PayPal dans Stripe demande un compte PayPal Business et un examen par Stripe et PayPal qui peut prendre plusieurs semaines ; Apple Pay demande d'enregistrer le domaine de la vitrine dans Stripe. Le « virement bancaire du client » n'est pas le virement de Stripe vers le compte du marchand (payout, section 6.7).

Hors périmètre pour l'instant : prélèvement SEPA, paiement en plusieurs fois.

Détail : modelisation.md (section 12), architecture.md (section 14), interfaces.md (section 14), ecrans.md (section 10).

---

## 7. Volet data et analytique

Les événements de domaine publiés par l'outbox sont une source idéale pour un pipeline analytique, qui prolonge naturellement le métier de data engineer.

- **Ingestion** : export des événements (commande créée, payée, expédiée, remboursée, stock modifié) vers un entrepôt analytique (DuckDB ou PostgreSQL dédié pour commencer).
- **Transformation** : modèles dbt (staging, intermédiaire, marts).
- **Indicateurs** : funnel de conversion, panier moyen, taux de remboursement, rotation des stocks, efficacité des promotions ; puis, à partir de N6 et N6b, ventes par type de produit, taux d'occupation des créneaux, revenu récurrent mensuel (MRR) et taux de résiliation (churn) ; enfin, le suivi du seuil de TVA de 10 000 € sur les ventes transfrontières aux particuliers (section 6.6).
- **Restitution** : un tableau de bord simple.

Ce volet peut démarrer dès N3, quand les premiers événements fiables existent.

---

## 8. Trois règles pour ne pas s'enliser

1. **La profondeur avant la largeur** : N0 doit marcher de bout en bout avant d'enrichir quoi que ce soit.
2. **Un front minimal au début** : les primitives backend d'abord, une vitrine Next.js simple à partir de N2.
3. **Démo + ADR** : un niveau n'est terminé qu'avec les deux.

---

## 9. Lectures de référence

| Livre | Ce qu'il apporte | Niveaux concernés |
|---|---|---|
| **Architecture Patterns with Python** (Harry Percival, Bob Gregory) | **À lire en premier.** Repository, unit of work, événements, outbox, CQRS, en Python, avec l'allocation de stock comme fil rouge. | N0 à N4, N9 |
| **Domain-Driven Design** (Eric Evans) | Bounded contexts, agrégats, langage omniprésent. | Tous, surtout N1 à N3 |
| **Implementing Domain-Driven Design** (Vaughn Vernon) | Mise en pratique : modules, événements de domaine, intégration entre contextes. | N3, N6, N8 |
| **Designing Data-Intensive Applications** (Martin Kleppmann) | Transactions, isolation, concurrence, réplication, flux d'événements. | N3, N4, N9 |
| **Patterns of Enterprise Application Architecture** (Martin Fowler) | Patterns de persistance et de logique métier, dont Money. | N0, N1, N5 |
| **Analysis Patterns** (Martin Fowler) | Quantity, Money, modèles de comptabilité et de stock. | N4, N5 |

Sources complémentaires : la documentation et le code source de Saleor et de Medusa, la documentation de l'API Stripe (paiements, webhooks, Stripe Tax, Stripe Connect).

---

## 10. Modèles de documents

### 10.1 Modèle d'ADR

```markdown
# ADR NNNN - Titre de la décision

- Statut : proposé | accepté | remplacé par ADR XXXX
- Date : AAAA-MM-JJ
- Niveau : NX
- Versions lues : Saleor vX.Y, Medusa vX.Y

## Contexte
Le problème à résoudre et les contraintes.

## Ce que j'avais conçu (étapes 1 et 2)
Ma modélisation initiale et pourquoi.

## Ce que font Saleor et Medusa (étape 4)
Leur approche, les différences avec la mienne.

## Décision
Ce que je retiens.

## Conséquences
Ce que la décision rend facile, ce qu'elle rend difficile, la dette acceptée.

## Ce que j'ai appris
Le principe réutilisable au-delà du e-commerce.
```

### 10.2 Modèle de journal de niveau

```markdown
# Niveau NX - Titre

## Objectif
## Ce qui a été livré
## Démo
Comment la lancer, ce qu'elle montre.
## ADR produits
## Ce qui a été laissé de côté (et pourquoi)
## Temps passé
## Ce que je ferais différemment
```

---

## 11. Questions ouvertes

**Décisions du 19 décembre 2026** : couleur d'accent pétrole conservée ; composants écrits à la main avec Tailwind, primitives Radix pour les composants interactifs complexes ; UUID v7 en base avec un préfixe de type dans l'API ; thème qui suit le réglage du système, sans bouton au départ ; icônes Lucide ; polices hébergées avec l'application ; pas de logo ni de Storybook pour l'instant ; vitrine et back-office dans un seul projet Next.js ; virement avec des délais fixes, des jours ouvrés du lundi au vendredi, un excédent traité à la main et un seul rappel la veille. Détail dans la section « Choix à trancher » de chaque document.

- **Rythme** : combien de temps par semaine sera consacré au projet ? La réponse permettra de transformer la progression en planning daté.
- **Front** : Next.js (comme les vitrines d'exemple de Saleor et Medusa) ou React/Vite (comme la maquette de LearnHub) ? **Décidé** : Next.js et Tailwind, choisis avec le design system.
- **Identifiants** : UUID v7 ou identifiants préfixés ? **Décidé le 19 décembre 2026** : UUID v7 en base, préfixe de type dans l'API (ADR 0003 en N0).
- **Dépôt** : public dès le départ ou privé jusqu'à N3 ? **Décidé** : public dès le départ ; le dépôt [tawounfouet/commercehub](https://github.com/tawounfouet/commercehub) est créé (section 3.4).
- **Licence** : MIT (simple et permissive, la plus courante pour un projet d'apprentissage public), Apache 2.0 (ajoute une clause sur les brevets) ou AGPL (impose de publier les modifications d'une version hébergée) ? À trancher avant le premier commit de code.
- **Démo publique** : déployer une version de démonstration en production, ou rester en recette ?
- **LearnHub** : relier CommerceHub à LearnHub pour vendre des cours (accès en ligne), et selon quel contrat ?
- **Juridique et fiscal** : faire valider les points de la section 6.6 (TVA par un expert-comptable, libellés et CGV par un juriste) avant toute mise en production.
- **Comptabilité** : quel logiciel comptable viser pour le premier connecteur (Pennylane, Sage, Accounting Studio), et à quel niveau le construire (section 6.7).
- **Accessibilité** : qui réalise l'audit RGAA avant une vente réelle, et à quel niveau publier la déclaration d'accessibilité (section 6.8).
- **Moyens de paiement** : lancer tôt la demande d'activation de PayPal dans Stripe ; régler les délais du virement (5 jours avant le créneau, 3 jours ouvrés d'attente) et le traitement des excédents (section 6.9).

---

## 12. Glossaire

| Terme | Définition |
|---|---|
| **ADR** | Architecture Decision Record : fiche courte qui trace une décision de conception, son contexte et ses conséquences. |
| **Avoir** | Document qui annule tout ou partie d'une facture déjà émise ; une facture n'est jamais modifiée. |
| **Agrégat** | Groupe d'objets du domaine traité comme une unité de cohérence (par exemple un panier et ses lignes). |
| **axe-core** | Bibliothèque open source qui détecte automatiquement une partie des défauts d'accessibilité d'une page. |
| **Balance transaction** | Chez Stripe, mouvement du solde du marchand : montant brut, commission et net d'un paiement ou d'un remboursement. |
| **Bounded context** | Frontière à l'intérieur de laquelle un modèle et son vocabulaire ont un sens précis. |
| **Capture** | Encaissement effectif d'un paiement préalablement autorisé. |
| **Compensation** | Action qui annule l'effet d'une étape déjà réalisée dans une saga. |
| **CQRS** | Séparation entre le modèle d'écriture et les modèles de lecture. |
| **EAV** | Entity-Attribute-Value : modèle de stockage d'attributs dynamiques en lignes plutôt qu'en colonnes. |
| **Fait générateur** | Événement qui rend une vente acquise : livraison du bien, activation de l'accès, prestation réalisée. |
| **FEC** | Fichier des écritures comptables, produit par le logiciel comptable ; CommerceHub fournit les faits, pas ce fichier. |
| **Event sourcing** | Stockage de l'état sous forme de suite d'événements, l'état courant étant reconstruit à partir d'eux. |
| **Headless** | Moteur e-commerce sans vitrine intégrée, exposé uniquement par API. |
| **IBAN virtuel** | Numéro de compte que Stripe attribue à un client pour qu'il paie par virement ; Stripe rapproche lui-même les fonds reçus de la commande. |
| **Idempotence** | Propriété d'une opération qui produit le même résultat qu'elle soit exécutée une ou plusieurs fois. |
| **Invariant** | Règle qui doit toujours être vraie (par exemple : le stock disponible n'est jamais négatif). |
| **Outbox (transactional)** | Table où l'on écrit les événements dans la même transaction que les données, pour les publier ensuite sans perte. |
| **Paiement express** | Paiement en un geste avec un portefeuille (Apple Pay, Google Pay), proposé en haut du checkout quand l'appareil l'accepte. |
| **Payment Element** | Composant de Stripe qui affiche les moyens de paiement et leurs champs dans la vitrine ; CommerceHub ne voit jamais les numéros de carte. |
| **Payout** | Virement de Stripe vers le compte bancaire du marchand, qui regroupe plusieurs balance transactions. |
| **Produits constatés d'avance** | Part d'une vente encaissée qui correspond à une période ou une livraison future, rattachée à l'exercice suivant lors de la clôture. |
| **RGAA** | Référentiel général d'amélioration de l'accessibilité : méthode française de contrôle de l'accessibilité numérique, fondée sur les WCAG. |
| **Saga** | Processus métier long découpé en étapes, chacune avec sa compensation. |
| **SKU** | Stock Keeping Unit : identifiant unique d'une variante vendable. |
| **Tranche verticale** | Fonctionnalité minimale qui traverse toutes les couches de bout en bout. |
| **UUID v7** | Identifiant unique dont le début est l'horodatage : les valeurs se trient dans l'ordre de création et restent groupées dans les index, contrairement à UUID v4. |
| **Variante** | Déclinaison vendable d'un produit (par exemple : t-shirt bleu, taille M). |
| **Virement bancaire (du client)** | Paiement que le client envoie depuis sa banque ; à ne pas confondre avec le payout, virement de Stripe vers le marchand. |
| **WCAG** | Web Content Accessibility Guidelines : règles internationales d'accessibilité du W3C, par niveaux A, AA et AAA. |
