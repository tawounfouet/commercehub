# CommerceHub - Architecture

> Comment CommerceHub est construit : le système dans son ensemble, puis l'intérieur du backend.
> Document vivant, construit avec la méthode WebTech Forge : il évolue à chaque ADR. La feuille de route (feuille-de-route.md) dit quoi construire et dans quel ordre.

---

## Comment lire ce document

- **Partie A** (sections 1 à 5) : le système vu de l'extérieur, ses composants, ses flux, son déploiement et son évolution par niveau.
- **Partie B** (sections 6 à 12) : l'organisation interne du backend en monolithe modulaire, puis un renvoi vers le modèle de domaine.
- Toute décision qui modifie ce document est tracée dans un ADR (`docs/adr/`), et ce document est mis à jour dans le même commit.
- Les éléments marqués (N8) ou (N9) n'existent pas encore : ils arrivent plus tard dans la progression.

## Sommaire

1. [Vue d'ensemble du système](#1-vue-densemble-du-système)
2. [Composants et responsabilités](#2-composants-et-responsabilités)
3. [Flux principaux](#3-flux-principaux)
4. [Déploiement et environnements](#4-déploiement-et-environnements)
5. [Évolution de l'architecture par niveau](#5-évolution-de-larchitecture-par-niveau)
6. [Monolithe modulaire](#6-monolithe-modulaire)
7. [Les modules](#7-les-modules)
8. [Règles de dépendance](#8-règles-de-dépendance)
9. [Structure interne d'un module](#9-structure-interne-dun-module)
10. [Structure du dépôt (proposition)](#10-structure-du-dépôt-proposition)
11. [Primitives partagées (`shared/`)](#11-primitives-partagées-shared)
12. [Modèle de domaine](#12-modèle-de-domaine)
13. [Préparation comptable](#13-préparation-comptable)
14. [Moyens de paiement](#14-moyens-de-paiement)

---

# Partie A - Le système

## 1. Vue d'ensemble du système

CommerceHub est un **backend headless** : il expose des API, sans vitrine intégrée. Autour de lui gravitent des clients (vitrine, back-office, apps tierces), des services externes (paiement, taxes, e-mails, stockage de fichiers) et un volet data alimenté par les événements de domaine.

Les éléments marqués **(N8)** ou **(N9)** arrivent plus tard dans la progression.

### Schéma ASCII

```
     +---------------------+  +---------------------+  +---------------------+
     |   Vitrine Next.js   |  |  Back-office admin  |  |  Apps tierces (N8)  |
     |   clients finaux    |  |      marchand       |  |    intégrations     |
     +----------+----------+  +----------+----------+  +----------+----------+
                |                        |                        |
                | HTTPS                  | HTTPS                  | HTTPS + jeton d'app
                v                        v                        v
+------------------------------------------------------------------------------------+
|                 BACKEND COMMERCEHUB  (FastAPI, VPS Hetzner)                        |
|                                                                                    |
|  +--------------------+  +--------------------+  +------------------------------+  |
|  |   API publique     |  |     API admin      |  |   Webhooks entrants          |  |
|  |   REST (GraphQL    |  |   authentification |  |   depuis Stripe,             |  |
|  |   en N8)           |  |   séparée          |  |   signature vérifiée         |  |
|  +---------+----------+  +---------+----------+  +--------------+---------------+  |
|            |                       |                            |                  |
|            v                       v                            v                  |
|  +------------------------------------------------------------------------------+  |
|  |                              MODULES MÉTIER                                  |  |
|  |   catalog   pricing   cart   order   payment   customer   inventory          |  |
|  |   promotion   tax   fulfillment   notification   channel   extension         |  |
|  +-------------------+----------------------------------------------------------+  |
|                      |                                                             |
|                      | une transaction :                                           |
|                      | données + événements                                        |
|                      v                                                             |
|  +-------------------------------------+       +------------------------------+    |
|  |  PostgreSQL                         | lit   |  Worker d'outbox             |    |
|  |  un schéma par module + outbox      |<------|  publie les événements       |    |
|  +-------------------------------------+       +---------------+--------------+    |
|                                                                |                   |
+----------------------------------------------------------------|-------------------+
                                                                 |
          +------------------------------+-----------------------+---------------+
          |                              |                                       |
          v                              v                                       v
+---------------------+     +-------------------------+     +--------------------------+
|  SERVICES EXTERNES  |     |  VOLET DATA (dès N3)    |     |  RECHERCHE (N9)          |
|                     |     |                         |     |  Meilisearch ou          |
|  Stripe        (M)  |     |  Entrepôt analytique    |     |  OpenSearch              |
|  Stripe Tax    (M)  |     |  (DuckDB / PostgreSQL)  |     |  modèles de lecture      |
|  Cloudflare R2 (M)  |     |          |              |     +--------------------------+
|  Resend        (W)  |     |          v              |
+---------------------+     |  dbt (staging, marts)   |
                            |          |              |
                            |          v              |
                            |  Tableau de bord        |
                            +-------------------------+
```

Lecture du schéma :

- **(M)** : les modules appellent directement Stripe, Stripe Tax et R2 quand ils ont besoin d'une réponse immédiate (créer une intention de paiement, calculer une taxe, téléverser une image).
- **(W)** : tout ce qui peut être différé passe par l'outbox et le worker : e-mails via Resend, webhooks sortants (N8), export vers le volet data, mise à jour de l'index de recherche (N9).
- Stripe rappelle CommerceHub via les webhooks entrants pour confirmer les paiements et les remboursements.

### Schéma Mermaid

```mermaid
flowchart LR
    subgraph Clients
        V["Vitrine Next.js<br/>clients finaux"]
        A["Back-office admin<br/>marchand"]
        T["Apps tierces (N8)<br/>intégrations"]:::later
    end

    subgraph Backend["Backend CommerceHub - FastAPI, VPS Hetzner"]
        API["API publique<br/>REST, GraphQL en N8"]
        ADM["API admin<br/>authentification séparée"]
        WH["Webhooks entrants<br/>Stripe, signés"]
        MOD["Modules métier<br/>catalog, pricing, cart, order,<br/>payment, customer, inventory,<br/>promotion, tax, fulfillment,<br/>entitlement, booking, subscription,<br/>notification, channel, extension"]
        PG[("PostgreSQL<br/>un schéma par module + outbox")]
        W["Worker d'outbox"]
    end

    subgraph Externes["Services externes"]
        S["Stripe<br/>paiements, remboursements"]
        ST["Stripe Tax<br/>taxes, prix TTC"]
        R2["Cloudflare R2<br/>images produits"]
        RS["Resend<br/>e-mails transactionnels"]
        LH["LearnHub (N6)<br/>accès aux cours"]:::later
    end

    subgraph Data["Volet data (dès N3)"]
        DW[("Entrepôt analytique<br/>DuckDB ou PostgreSQL")]
        DBT["dbt<br/>staging, marts"]
        BI["Tableau de bord<br/>conversion, panier moyen"]
    end

    SR["Recherche (N9)<br/>Meilisearch ou OpenSearch"]:::later

    V -->|HTTPS| API
    A -->|HTTPS| ADM
    T -.->|HTTPS + jeton| API
    S -->|webhooks signés| WH

    API --> MOD
    ADM --> MOD
    WH --> MOD

    MOD -->|données + événements,<br/>même transaction| PG
    MOD -->|appels synchrones| S
    MOD --> ST
    MOD --> R2

    W -->|lit l'outbox| PG
    W --> RS
    W -.->|accès en ligne| LH
    W -->|événements| DW
    W -.->|webhooks sortants| T
    W -.->|indexation| SR

    DW --> DBT --> BI

    classDef later stroke-dasharray: 5 5
```

## 2. Composants et responsabilités

| Composant | Responsabilité | Technologie | Apparaît en |
|---|---|---|---|
| Vitrine | Parcours d'achat côté client final | Next.js (minimal) | N0 (rudimentaire), N2 |
| Back-office admin | Gestion du catalogue, des commandes, des stocks | À définir (pages simples, puis plus riche) | N1 |
| Apps tierces | Intégrations externes via API et webhooks | Jetons d'app, permissions | N8 |
| API publique | Lecture du catalogue, panier, checkout, compte client | FastAPI, REST (GraphQL en N8) | N0 |
| API admin | Opérations du marchand, authentification séparée | FastAPI | N1 |
| Webhooks entrants | Réception des événements Stripe, vérification de signature, déduplication | FastAPI | N0 (paiement), N3 (complet) |
| Modules métier | Toute la logique du domaine (voir 7) | Python, SQLAlchemy | N0 à N8 |
| PostgreSQL | Données des modules et table d'outbox | PostgreSQL, un schéma par module | N0 |
| Worker d'outbox | Publication fiable des événements, effets différés | Processus Python séparé | N0 (simple), N3 (fiabilisé) |
| Stripe | Paiements, captures, remboursements | API Stripe | N0 |
| Stripe Tax | Calcul des taxes, prix TTC | API Stripe Tax | N5 |
| Cloudflare R2 | Stockage des images produits | API compatible S3 | N1 |
| Resend | E-mails transactionnels | API Resend | N0 |
| Stripe Billing | Abonnements et factures récurrentes | API Stripe Billing, webhooks `invoice.*` et `customer.subscription.*` | N6b |
| LearnHub | Accès aux cours vendus comme produits `online_access` | API LearnHub via un adaptateur, puis webhook sortant | N6 (optionnel) |
| Volet data | Analytique à partir des événements | DuckDB ou PostgreSQL, dbt | N3 |
| Recherche | Recherche plein texte et facettes | Meilisearch ou OpenSearch | N9 |

Les contrats de chaque point d'entrée (API store et admin, webhooks, interfaces publiques des modules, événements de domaine) sont détaillés dans **interfaces.md**.

## 3. Flux principaux

### 3.1 Achat et paiement (N0, fiabilisé en N3)

Le paiement n'est considéré comme acquis qu'à la réception du webhook Stripe, jamais sur la seule réponse du navigateur.

Schéma ASCII :

```
Client        Vitrine           Backend                 PostgreSQL            Stripe          Worker          Resend
   |             |                 |                         |                   |               |               |
   | valide      |                 |                         |                   |               |               |
   |------------>|                 |                         |                   |               |               |
   |             | POST complete   |                         |                   |               |               |
   |             |---------------->|                         |                   |               |               |
   |             |                 | créer PaymentIntent (idempotent)            |               |               |
   |             |                 |-------------------------------------------->|               |               |
   |             |                 | client_secret           |                   |               |               |
   |             |                 |<--------------------------------------------|               |               |
   |             |                 | commande + OrderPlaced  |                   |               |               |
   |             |                 |------------------------>|                   |               |               |
   |             | client_secret   |                         |                   |               |               |
   |             |<----------------|                         |                   |               |               |
   |             | confirmation du paiement (Stripe.js)      |                   |               |               |
   |             |-------------------------------------------------------------->|               |               |
   |             |                 | webhook payment_intent.succeeded            |               |               |
   |             |                 |<--------------------------------------------|               |               |
   |             |                 | vérifie la signature,   |                   |               |               |
   |             |                 | déduplique              |                   |               |               |
   |             |                 | "payée" + OrderPaid     |                   |               |               |
   |             |                 |------------------------>|                   |               |               |
   |             |                 |                         | lit les événements|               |               |
   |             |                 |                         |<----------------------------------|               |
   |             |                 |                         |                   |               | e-mail        |
   |             |                 |                         |                   |               |-------------->|
   |             |                 |                         | marque publié     |               |               |
   |             |                 |                         |<----------------------------------|               |
   |             |                 |                         |                   |               |               |
```

Schéma Mermaid :

```mermaid
sequenceDiagram
    autonumber
    actor C as Client
    participant V as Vitrine Next.js
    participant B as Backend (modules)
    participant DB as PostgreSQL
    participant S as Stripe
    participant W as Worker d'outbox
    participant R as Resend

    C->>V: Valide le panier
    V->>B: POST /store/v1/carts/{id}/complete (clé d'idempotence)
    B->>S: Créer un PaymentIntent (clé d'idempotence)
    S-->>B: client_secret
    B->>DB: Commande "en attente de paiement" + événement OrderPlaced (une transaction)
    B-->>V: client_secret
    V->>S: Confirmation du paiement (Stripe.js)
    S-->>B: Webhook payment_intent.succeeded (signé)
    B->>B: Vérifier la signature, dédupliquer l'événement
    B->>DB: Commande "payée" + événement OrderPaid (une transaction)
    W->>DB: Lire les événements non publiés
    W->>R: Envoyer l'e-mail de confirmation
    W->>DB: Marquer l'événement comme publié
```

### 3.2 Transactional outbox

L'outbox garantit qu'un changement d'état et l'événement qui l'annonce sont écrits ensemble, ou pas du tout. La livraison est **au moins une fois** : chaque consommateur doit donc être idempotent.

Schéma ASCII :

```
   Module (ex. order)                PostgreSQL                         Worker d'outbox
          |                               |                                    |
          |  BEGIN                        |                                    |
          |  UPDATE orders ...            |                                    |
          |  INSERT INTO outbox (event)   |                                    |
          |  COMMIT --------------------->|                                    |
          |                               |   SELECT ... FROM outbox           |
          |                               |   WHERE published_at IS NULL       |
          |                               |   FOR UPDATE SKIP LOCKED           |
          |                               |<-----------------------------------|
          |                               |                                    |--> effet (e-mail,
          |                               |                                    |    webhook, export)
          |                               |   UPDATE outbox SET published_at   |
          |                               |<-----------------------------------|
          |                               |                                    |
   En cas d'arrêt du worker entre l'effet et la mise à jour, l'événement est
   rejoué au redémarrage : d'où l'idempotence obligatoire des consommateurs.
```

Schéma Mermaid :

```mermaid
sequenceDiagram
    participant M as Module (ex. order)
    participant DB as PostgreSQL
    participant W as Worker d'outbox
    participant X as Consommateur (e-mail, webhook, export)

    M->>DB: BEGIN
    M->>DB: UPDATE orders ...
    M->>DB: INSERT INTO outbox (événement)
    M->>DB: COMMIT
    loop Toutes les N secondes
        W->>DB: SELECT non publiés FOR UPDATE SKIP LOCKED
        W->>X: Délivrer l'événement (idempotent)
        W->>DB: UPDATE outbox SET published_at = now()
    end
    Note over W,X: Arrêt entre la livraison et la mise à jour = rejeu au redémarrage
```

### 3.3 Réservation de stock (N4)

```mermaid
sequenceDiagram
    participant B as Module cart / order
    participant I as Module inventory
    participant DB as PostgreSQL

    B->>I: Réserver 1 unité de la variante X
    I->>DB: SELECT niveau de stock FOR UPDATE
    alt Quantité disponible suffisante
        I->>DB: INSERT réservation (expire dans 15 min) et MAJ quantité réservée
        I-->>B: Réservation acceptée
    else Rupture
        I-->>B: Refus (stock insuffisant)
    end
    Note over I,DB: Une tâche libère les réservations expirées
```

Le choix entre verrou pessimiste (ci-dessus) et verrou optimiste fait partie des comparaisons à mesurer en N4.

### 3.4 Livraison selon le type de produit (N6)

Le paiement confirmé (`order.paid`) est le seul déclencheur. Chaque module de livraison écoute cet événement et ne traite que les lignes de son mode de livraison : il n'y a pas de module central qui connaîtrait tous les types de produits.

```mermaid
flowchart LR
    OP(["order.paid"]) --> FUL["fulfillment<br/>lignes shipment"]
    OP --> ENT["entitlement<br/>lignes download, license_key, online_access"]
    OP --> BKG["booking<br/>lignes service"]
    OP --> SUB["subscription (N6b)<br/>lignes en abonnement"]
    FUL --> C1["Colis expédié"]
    ENT --> C2["Lien signé, clé de licence<br/>ou accès LearnHub"]
    BKG --> C3["Rendez-vous demandé<br/>ou confirmé"]
    SUB --> C4["Abonnement créé"]
    C1 --> N["notification : e-mails"]
    C2 --> N
    C3 --> N
    C4 --> N
```

### 3.5 Renouvellement d'un abonnement (N6b)

```mermaid
sequenceDiagram
    participant SB as Stripe Billing
    participant WH as Webhooks entrants
    participant SUB as Module subscription
    participant ORD as Module order
    participant DEL as Modules de livraison
    participant N as Notification

    SB-->>WH: invoice.paid (signé)
    WH->>SUB: Vérifier, dédupliquer par invoice_ref
    SUB->>SUB: Cycle payé, période prolongée
    SUB->>ORD: Créer une commande de renouvellement (kind = renewal)
    ORD-->>DEL: order.paid
    DEL->>DEL: Prolonger l'accès, préparer la box ou planifier la prestation
    SUB-->>N: subscription.renewed
    Note over SB,SUB: invoice.payment_failed fait passer l'abonnement en past_due et déclenche les relances
```

## 4. Déploiement et environnements

Schéma ASCII :

```
  Développeur
      |
      | git push
      v
+-------------+      +------------------------------+
|   GitHub    |----->|  CI                          |
|   (dépôt)   |      |  lint, typage, tests,        |
+-------------+      |  migrations vérifiées        |
                     +---------------+--------------+
                                     |
             +-----------------------+-----------------------+
             |                       |                       |
             v                       v                       v
     +---------------+       +---------------+       +-----------------------------------+
     |   preview     |       |   recette     |       |   prod (facultatif)               |
     |   par branche |       |   Neon        |       |   VPS Hetzner                     |
     +---------------+       +---------------+       |                                   |
                                                     |   Internet                        |
  dev : tout en local, hors Docker                   |      |                            |
  PostgreSQL local, uv run, npm run                  |      v                            |
                                                     |   Reverse proxy + TLS             |
  Infra : Terraform (provisionnement)                |   (Caddy ou Nginx)                |
          Ansible (déploiement)                      |      |                            |
                                                     |      +--> FastAPI (uvicorn)       |
                                                     |      +--> Worker d'outbox         |
                                                     |   PostgreSQL auto-géré            |
                                                     |   sauvegardes vers R2             |
                                                     +-----------------------------------+
```

Schéma Mermaid :

```mermaid
flowchart TB
    DEV["Développeur<br/>dev local hors Docker<br/>PostgreSQL local, uv run, npm run"]
    GH["GitHub<br/>dépôt"]
    CI["CI<br/>lint, typage, tests, migrations"]
    PRV["preview<br/>par branche"]
    REC["recette<br/>Neon"]

    subgraph PROD["prod (facultatif) - VPS Hetzner"]
        RP["Reverse proxy + TLS<br/>Caddy ou Nginx"]
        APP["FastAPI (uvicorn)"]
        WK["Worker d'outbox"]
        DB[("PostgreSQL auto-géré")]
        BK["Sauvegardes vers R2"]
        RP --> APP
        APP --> DB
        WK --> DB
        DB --> BK
    end

    TF["Terraform<br/>provisionnement"]
    AN["Ansible<br/>déploiement"]

    DEV -->|git push| GH --> CI
    CI --> PRV
    CI --> REC
    CI --> PROD
    TF -.-> PROD
    AN -.-> PROD
```

Les choix marqués « ou » (Caddy ou Nginx, par exemple) restent à trancher dans un ADR au moment de la mise en recette.

## 5. Évolution de l'architecture par niveau

| Niveau | Ce qui apparaît ou change dans l'architecture |
|---|---|
| N0 | API publique minimale, modules catalog, cart, order, payment, notification ; PostgreSQL ; worker simple ; Stripe et Resend ; vitrine rudimentaire |
| N1 | API admin, catalogue complet, R2 pour les images |
| N2 | Module customer, vitrine Next.js plus complète |
| N3 | Outbox fiabilisée, webhooks entrants complets, début du volet data ; commissions Stripe enregistrées |
| N4 | Module inventory, réservations, tests de concurrence |
| N5 | Modules pricing complet, promotion, tax ; Stripe Tax ; factures et avoirs, virements Stripe, export des faits de vente |
| N6 | Module fulfillment, sagas avec compensation ; modules entitlement (numérique, adaptateur LearnHub) et booking (prestations) |
| N6b | Module subscription, intégration Stripe Billing, commandes de renouvellement |
| N7 | Module channel, contexte de canal propagé dans toutes les couches |
| N8 | Module extension, webhooks sortants, apps tierces, GraphQL éventuel ; EXTERNAL_REF et connecteur comptable d'exemple |
| N9 | Recherche (CQRS), event sourcing de la commande, extraction éventuelle d'un module en service, observabilité distribuée |

# Partie B - L'intérieur du backend

## 6. Monolithe modulaire

CommerceHub démarre comme un **monolithe modulaire** : un seul déploiement, mais des modules aux frontières strictes. C'est le meilleur compromis pour apprendre : on travaille les frontières de domaine sans payer tout de suite le coût d'un système distribué.

Deux philosophies à comparer pendant le projet :

- **Medusa v2** : modules très isolés, chacun avec ses données, reliés par des liens déclarés et orchestrés par des workflows.
- **Saleor** : apps Django plus couplées, avec un modèle riche et des relations directes entre entités.

Extraire un module en service séparé plus tard est un niveau d'apprentissage en soi.

## 7. Les modules

| Module | Responsabilité | Niveau d'apparition |
|---|---|---|
| `catalog` | Produits, variantes, options, attributs, catégories, médias | N0 (minimal), N1 |
| `pricing` | Prix par variante, devise, listes de prix, canaux | N0 (minimal), N5 |
| `cart` | Panier, lignes, checkout | N0 (minimal), N2 |
| `order` | Commandes, machine à états, historique ; factures et avoirs, TVA figée par ligne (section 13) | N0 (minimal), N3, N5 |
| `payment` | Intentions de paiement, transactions, remboursements ; commissions et virements Stripe (section 13) | N0 (minimal), N3, N5 |
| `customer` | Clients, adresses, comptes ; identité fiscale de l'acheteur (section 13) | N2, N5 |
| `inventory` | Entrepôts, niveaux de stock, réservations | N4 |
| `promotion` | Règles de remise, codes promo | N5 |
| `tax` | Calcul des taxes (Stripe Tax), règles d'arrondi | N5 |
| `fulfillment` | Expéditions, retours | N6 |
| `entitlement` | Livraison numérique : fichiers, clés de licence, accès en ligne (LearnHub) ; révocation | N6 |
| `booking` | Prestations de service : offres, créneaux, rendez-vous | N6 |
| `subscription` | Plans d'abonnement, abonnements, cycles de facturation (Stripe Billing) | N6b |
| `notification` | E-mails transactionnels, abonnés aux événements | N0 |
| `channel` | Canaux de vente, devises et entrepôts par canal | N7 |
| `extension` | Webhooks sortants, plugins, apps tierces | N8 |
| `search` | Modèles de lecture pour la recherche | N9 |

## 8. Règles de dépendance

1. Un module n'accède **jamais** aux tables d'un autre module. Chaque module possède son schéma PostgreSQL.
2. Un module expose une **interface publique** (fonctions de service, DTO). Tout le reste est privé.
3. La communication asynchrone passe par des **événements de domaine** publiés via une **transactional outbox**.
4. Les références entre modules se font par identifiant, jamais par clé étrangère inter-schémas.
5. Ces règles sont vérifiées automatiquement (par exemple avec import-linter) dans la CI.

## 9. Structure interne d'un module

Inspirée de *Architecture Patterns with Python* :

```
src/commercehub/modules/<module>/
  domain/          # entités, value objects, invariants, événements (Python pur, sans ORM)
  application/     # services, commandes, gestionnaires d'événements
  infrastructure/  # repositories SQLAlchemy, adaptateurs (Stripe, Resend...)
  api/             # routes FastAPI, schémas Pydantic
  public.py        # l'interface publique du module
```

## 10. Structure du dépôt (proposition)

```
commercehub/
  src/commercehub/
    modules/            # un dossier par module (voir 7)
    shared/             # Money, identifiants, outbox, unit of work, bus d'événements
    entrypoints/        # application FastAPI, worker d'outbox, CLI
  migrations/           # Alembic, une branche ou un dossier par module
  tests/
    unit/
    integration/
    property/
    concurrency/
  docs/
    feuille-de-route.md # quoi construire et dans quel ordre
    architecture.md     # ce document
    modelisation.md     # modèle de domaine (entités, ERD)
    interfaces.md       # contrats : API, interfaces des modules, événements
    ecrans.md           # écrans, parcours et maquettes basse fidélité
    design-system.md    # couleurs, typographie, composants, accessibilité
    openapi/            # spécifications OpenAPI générées (store, admin)
    events/             # JSON Schema des événements de domaine
    adr/                # 0001-xxx.md, 0002-xxx.md...
    niveaux/            # un journal par niveau (N0.md, N1.md...)
    comparaisons/       # notes de lecture Saleor / Medusa
  storefront/           # vitrine minimale (à partir de N2)
  infra/                # Terraform + Ansible
  data/                 # pipeline analytique (voir la feuille de route, section 7)
```

## 11. Primitives partagées (`shared/`)

- **Money** : montant en entier (unités mineures, par exemple les centimes) + code devise ISO 4217. Pas de `float`, jamais. Calculs intermédiaires en `Decimal`, avec une règle d'arrondi explicite et unique.
- **Identifiants** : UUID (v7 pour l'ordre chronologique) ou identifiants préfixés (`prod_...`, `ord_...`), à trancher dans un ADR. **Décidé le 19 décembre 2026** : UUID v7 en base (fonction `uuidv7()` de PostgreSQL 18, `uuid.uuid7()` de Python 3.14), exposés dans l'API avec un préfixe de type (`prod_`, `ord_`, `cart_`) calculé par une seule fonction de `shared/`. ADR 0003 en N0.
- **Unit of Work** : une transaction applicative englobe les écritures du module et l'insertion des événements dans l'outbox.
- **Outbox** : table d'événements à publier, lue par un worker, avec livraison au moins une fois et consommateurs idempotents.
- **Horloge injectable** : pour tester les réservations qui expirent, les promotions datées, etc.
- **Textes juridiques versionnés** (`LEGAL_TEXT`) : renonciation au droit de rétractation, conditions d'abonnement, CGV ; une version publiée n'est jamais modifiée, pour garder la preuve de ce que chaque client a accepté (voir modelisation.md, section 4.2).
- **Références externes** (`EXTERNAL_REF`, N8) : correspondance entre un objet de CommerceHub et son identifiant dans un système externe (logiciel comptable, LearnHub), pour synchroniser sans doublon (voir la section 13).

---

## 12. Modèle de domaine

Le modèle de domaine fait l'objet d'un document séparé : **modelisation.md** (dans le dépôt : `docs/modelisation.md`).

Il contient la vue par module, l'ERD simplifié, l'ERD complet (41 tables, plus 9 tables proposées pour la préparation comptable, section 11), les types de produits (physiques, numériques, services) et les abonnements, le dictionnaire des entités, les cycles de vie (commande, paiement, panier, accès numérique, rendez-vous, abonnement), les contraintes et les choix encore ouverts. Il applique les règles de ce document : un schéma PostgreSQL par module, et aucune clé étrangère entre deux modules (section 8).

---

## 13. Préparation comptable

> Section ajoutée en décembre 2026. Elle ne change ni les modules ni les règles décrits plus haut : elle précise ce que chaque module enregistre pour qu'un logiciel comptable puisse s'y brancher plus tard.

### 13.1 Une frontière, pas un module

CommerceHub **n'a pas de module comptable**. Il enregistre les faits économiques avec tout leur détail ; un **connecteur**, extérieur aux modules métier, les traduit en écritures pour un logiciel comptable (Pennylane, Sage, Accounting Studio...) ou pour un futur module.

```mermaid
flowchart LR
    subgraph CH["CommerceHub (monolithe modulaire)"]
        ORD["order<br/>factures, avoirs,<br/>TVA par ligne, ventes acquises"]
        PAY["payment<br/>commissions, virements"]
        CUS["customer<br/>identité fiscale"]
        OUT[("outbox")]
        EXT[("EXTERNAL_REF<br/>shared")]
        API["API admin<br/>documents, virements,<br/>export sales-facts"]
    end

    DATA["volet data<br/>(dès N3)"]
    CONN["connecteur comptable<br/>(plus tard)<br/>mapping vers les comptes"]
    SOFT["logiciel comptable<br/>ou futur module"]

    ORD --> OUT
    PAY --> OUT
    CUS --> OUT
    OUT -->|"événements financiers"| DATA
    OUT -.->|"webhooks sortants (N8)"| CONN
    API -.->|"rattrapage, export"| CONN
    CONN -.->|"écritures"| SOFT
    CONN -.->|"identifiants externes"| EXT
```

Les traits pointillés désignent ce qui n'existe pas encore. Rien dans CommerceHub ne dépend du connecteur : s'il n'existe jamais, les primitives restent utiles au volet data et au back-office.

### 13.2 Ce que chaque module enregistre

| Module | Ce qu'il enregistre en plus | Niveau |
|---|---|---|
| `catalog` | La nature de revenu de chaque variante (`revenue_category`) : marchandise, service, service numérique, abonnement | N1 |
| `order` | Détail de la TVA par ligne (pays, régime, taux, base, montant) ; frais facturés en lignes propres ; factures et avoirs immuables à numérotation continue ; date où chaque vente est acquise et période de service | N3 à N6 |
| `payment` | Pour chaque paiement et remboursement : brut, commission, net ; virements Stripe et leur rapprochement | N3, N5 |
| `customer` | Identité fiscale de l'acheteur : particulier ou entreprise, raison sociale, numéro de TVA, SIREN | N5 |
| `tax` | Inchangé : il calcule ; le module order fige le résultat ligne par ligne | N5 |
| `shared` | EXTERNAL_REF : correspondance entre un objet CommerceHub et son identifiant dans un système externe | N8 |

### 13.3 Règles

1. **Aucun code comptable dans les modules métier.** Les modules manipulent des natures neutres (`revenue_category`, `regime`, `tax_code`) ; le choix des comptes vit dans le connecteur.
2. **Les faits financiers sont immuables.** Une facture, un avoir, une balance transaction ne sont jamais modifiés ; une erreur se corrige par un fait inverse.
3. **Les faits sont autosuffisants.** Un événement financier contient tout ce qu'il faut pour comptabiliser le fait, sans rappeler l'API.
4. **Le connecteur est un adaptateur.** Il respecte les mêmes règles que LearnHub : il consomme des contrats publics (webhooks sortants, API admin), n'accède jamais aux tables, et reste idempotent grâce au numéro de document et à EXTERNAL_REF.
5. **La numérotation des documents est garantie par la base**, dans la transaction qui émet le document, pour qu'il n'y ait jamais de trou (voir modelisation.md, section 11.5).

### 13.4 Ce qui reste en dehors de CommerceHub

- Le plan comptable, le mapping vers les comptes et les journaux.
- Les écritures, le grand livre, la clôture et le calcul des produits constatés d'avance à la clôture.
- Le fichier des écritures comptables (FEC).
- La transmission des factures électroniques et du e-reporting à l'administration, qui passe par une plateforme agréée (CommerceHub fournit les données ; le choix de l'outil reste ouvert).

Le détail des tables est dans modelisation.md, section 11 ; les contrats (événements, endpoints, interfaces) dans interfaces.md, section 13.

---

## 14. Moyens de paiement

Décision du 19 décembre 2026 : carte bancaire, Apple Pay, Google Pay et PayPal pour tous les produits ; virement bancaire du client pour les paniers qui contiennent une prestation. Les tables sont dans modelisation.md, section 12, les contrats dans interfaces.md, section 14 et les écrans dans ecrans.md, section 10.

### 14.1 Un seul prestataire

```
Vitrine (Next.js)                         CommerceHub (FastAPI)                  Stripe
  Payment Element  <-- client_secret ----  payment : moyens autorisés    --->  PaymentIntent
  (Carte, Apple Pay,                        pour cette commande                 (card, paypal,
   Google Pay, PayPal,                                                           customer_balance)
   Virement)       ---- confirmation ---------------------------------------->
                                           webhooks <------------------------  événements
```

- CommerceHub choisit les moyens autorisés pour chaque commande et les passe à l'intention de paiement. Le Payment Element n'affiche que ceux-là, et seulement ceux que l'appareil du client sait utiliser (Apple Pay sur un appareil Apple, Google Pay sur un navigateur compatible).
- PayPal et le virement passent par Stripe, pas par une intégration séparée : le module payment n'a qu'un adaptateur, et le rapprochement comptable reste unique.
- Le virement utilise les virements bancaires de Stripe : un IBAN virtuel par client, que Stripe rapproche lui-même de l'intention de paiement ouverte.

### 14.2 Flux d'un paiement par virement

```mermaid
sequenceDiagram
    participant V as Vitrine
    participant C as CommerceHub
    participant S as Stripe
    participant B as Banque du client
    V->>C: POST /carts/{id}/complete
    C->>C: retient le créneau (SLOT_HOLD, 3 jours ouvrés)
    C->>S: crée le client Stripe si besoin, puis le PaymentIntent
    C-->>V: client_secret, moyens autorisés
    V->>S: confirme avec « Virement »
    S-->>C: webhook : instructions de virement
    C->>C: paiement awaiting_transfer, e-mail avec IBAN et référence
    B->>S: virement du client
    S-->>C: webhook : paiement réussi
    C->>C: order.paid, retenue convertie en rendez-vous, accès ouverts
    Note over C: sans fonds à la date limite : tâche d'expiration,<br/>paiement et commande annulés, créneau libéré
```

### 14.3 Ce que fait chaque module

| Module | Rôle |
|---|---|
| cart | Expose les moyens disponibles pour le panier et, pour le virement, la raison s'il ne l'est pas |
| payment | Calcule les moyens autorisés, crée le client Stripe si besoin, enregistre `method`, `wallet`, montants reçus et instructions, expire les virements en retard |
| booking | Pose, convertit et libère les retenues de créneau (SLOT_HOLD) |
| order | Reste `pending_payment` pendant l'attente, passe à `paid` ou `canceled` |
| notification | E-mail avec les coordonnées du virement, relance avant la date limite, e-mail d'expiration |

### 14.4 Tâche d'expiration

Une tâche planifiée, dans le worker existant, passe toutes les 15 minutes. Pour chaque paiement `awaiting_transfer` dont `expires_at` est dépassé, elle annule l'intention de paiement chez Stripe, passe le paiement à `canceled`, et publie l'événement qui annule la commande et libère la retenue. Les annulations passent par l'outbox, comme le reste. Un virement qui arrive après l'expiration reste sur le solde du client chez Stripe et apparaît dans le back-office, pour être remboursé.
