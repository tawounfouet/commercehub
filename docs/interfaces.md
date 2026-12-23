# CommerceHub - Interfaces et contrats

> Ce que chaque partie de CommerceHub promet aux autres : les API REST, les interfaces publiques des modules, les événements de domaine et les webhooks.
> Document vivant, construit avec la méthode WebTech Forge : les contrats sont écrits **avant** le code, puis confrontés à Saleor et Medusa.
> Documents liés : feuille-de-route.md, architecture.md, modelisation.md.

---

## Comment lire ce document

- La **section 1** montre tous les contrats d'un coup d'œil et qui les utilise.
- Les **sections 2 à 4** décrivent les API REST : conventions communes, API publique (`store`), API d'administration (`admin`).
- La **section 5** décrit les interfaces entre modules, à l'intérieur du backend, y compris les modules qui livrent le numérique, les prestations et les abonnements (5.6).
- Les **sections 6 à 8** décrivent les contrats asynchrones : événements de domaine, webhooks entrants (Stripe) et sortants.
- Les **sections 9 à 11** couvrent les erreurs, le versionnement et l'ordre d'apparition des contrats par niveau.
- La **section 13** regroupe les contrats de la préparation comptable : événements financiers, endpoints, interfaces, webhooks Stripe et erreurs.
- La **section 14** regroupe les contrats des moyens de paiement : moyens disponibles par panier, suivi d'un virement, endpoints, webhooks, événements et erreurs.

**Règle de vérité** : ce document décrit l'intention. Dès qu'un contrat existe dans le code, la spécification OpenAPI générée par FastAPI (`docs/openapi/`) et les schémas JSON des événements (`docs/events/`) font foi, et ce document est mis à jour dans le même commit.

Les exemples (identifiants, montants, noms) sont fictifs.

## Sommaire

1. [Vue d'ensemble des contrats](#1-vue-densemble-des-contrats)
2. [Conventions communes des API REST](#2-conventions-communes-des-api-rest)
3. [API publique (store)](#3-api-publique-store)
4. [API d'administration (admin)](#4-api-dadministration-admin)
5. [Interfaces publiques des modules](#5-interfaces-publiques-des-modules)
6. [Événements de domaine](#6-événements-de-domaine)
7. [Webhooks entrants (Stripe)](#7-webhooks-entrants-stripe)
8. [Webhooks sortants (N8)](#8-webhooks-sortants-n8)
9. [Erreurs](#9-erreurs)
10. [Versionnement et tests de contrat](#10-versionnement-et-tests-de-contrat)
11. [Contrats par niveau](#11-contrats-par-niveau)
12. [Choix à trancher](#12-choix-à-trancher)
13. [Préparation comptable](#13-préparation-comptable)
14. [Moyens de paiement](#14-moyens-de-paiement)

---

## 1. Vue d'ensemble des contrats

Six familles de contrats, deux synchrones vers l'extérieur, une synchrone à l'intérieur, trois asynchrones.

| Contrat | Style | Producteur | Consommateurs | Format de référence |
|---|---|---|---|---|
| API publique `store` | Synchrone, REST/JSON | Backend | Vitrine, apps tierces (N8) | OpenAPI 3.1 |
| API d'administration `admin` | Synchrone, REST/JSON | Backend | Back-office, apps tierces (N8) | OpenAPI 3.1 |
| Interfaces publiques des modules | Synchrone, appel Python | Chaque module (`public.py`) | Les autres modules | Protocoles Python typés + DTO |
| Événements de domaine | Asynchrone, outbox | Chaque module | Autres modules, worker, volet data | Enveloppe JSON + JSON Schema par type |
| Webhooks entrants | Asynchrone, HTTP | Stripe | Module payment | Événements Stripe signés |
| Webhooks sortants (N8) | Asynchrone, HTTP | Backend | Apps tierces | Enveloppe d'événement signée |

### 1.1 Schéma ASCII

```
  CONSOMMATEURS                  CONTRATS                          BACKEND COMMERCEHUB
  -------------                  --------                          -------------------

  Vitrine Next.js  ---------->  API store   /store/v1/*  ---+
                                                            |      +---------------------------+
  Back-office      ---------->  API admin   /admin/v1/*  ---+----> |  routes FastAPI           |
                                                            |      |          |                |
  Apps tierces (N8) -------->  API store + admin (jeton) ---+      |          v                |
                                                                   |  interfaces publiques     |
  Stripe           ---------->  Webhooks entrants              --> |  des modules (public.py)  |
                                /webhooks/stripe                   |          |                |
                                                                   |          v                |
                                                                   |  modules + outbox         |
                                                                   +-------------+-------------+
                                                                                 |
                                                                   événements de domaine
                                                                                 |
                                       +-----------------------------------------+------------------+
                                       |                         |                                  |
                                       v                         v                                  v
                               autres modules            worker : e-mails,                  Webhooks sortants (N8)
                               (abonnés)                 volet data, recherche              --> apps tierces
```

### 1.2 Schéma Mermaid

```mermaid
flowchart LR
    subgraph Consommateurs
        V["Vitrine Next.js"]
        BO["Back-office"]
        T["Apps tierces (N8)"]
        S["Stripe"]
    end

    subgraph Contrats["Contrats exposés"]
        STORE["API store<br/>/store/v1"]
        ADMIN["API admin<br/>/admin/v1"]
        WIN["Webhooks entrants<br/>/webhooks/stripe"]
        WOUT["Webhooks sortants (N8)"]
    end

    subgraph Backend["Backend CommerceHub"]
        R["Routes FastAPI"]
        PUB["Interfaces publiques<br/>des modules"]
        MOD["Modules + outbox"]
        EV["Événements de domaine"]
        W["Worker"]
    end

    V --> STORE
    BO --> ADMIN
    T -.-> STORE
    T -.-> ADMIN
    S --> WIN

    STORE --> R
    ADMIN --> R
    WIN --> R
    R --> PUB --> MOD
    MOD --> EV
    EV --> PUB
    EV --> W
    W -.-> WOUT -.-> T
```

---

## 2. Conventions communes des API REST

### 2.1 Généralités

| Sujet | Convention |
|---|---|
| Préfixes | `/store/v1` pour l'API publique, `/admin/v1` pour l'administration, `/webhooks/...` pour les webhooks entrants |
| Format | JSON en UTF-8, champs en `snake_case` |
| Identifiants | Chaînes opaques : UUID v7 en base, exposés avec un préfixe de type (`prod_`, `ord_`, `cart_`...), décidé le 19 décembre 2026 (section 12) |
| Dates | ISO 8601 en UTC, par exemple `2026-12-19T10:42:00Z` |
| Montants | Objet `Money` : `{"amount": 2990, "currency": "EUR"}`, montant entier en unités mineures, jamais de flottant |
| Langue des messages d'erreur | Français, avec un `code` stable en anglais pour les programmes |
| Documentation | OpenAPI 3.1 générée par FastAPI, publiée sur `/store/v1/openapi.json` et `/admin/v1/openapi.json` |

### 2.2 Pagination, tri et filtres

- Pagination **par curseur** : `?limit=20&cursor=...`. La réponse contient `next_cursor` (ou `null` à la fin). `limit` vaut 20 par défaut, 100 au maximum.
- Tri : `?order=created_at` ou `?order=-created_at` (décroissant).
- Filtres : un paramètre par champ, par exemple `?status=published&category_id=...`.

```json
{
  "items": [ { "id": "prod_01J...", "title": "T-shirt coton bio" } ],
  "next_cursor": "eyJpZCI6InByb2RfMDFKIn0"
}
```

### 2.3 Idempotence

- Toute requête `POST` qui crée quelque chose ou déclenche un effet (paiement, remboursement, complétion du panier) accepte un en-tête `Idempotency-Key`. Il est **obligatoire** sur `POST /store/v1/carts/{id}/complete` et sur les remboursements admin.
- Même clé et même corps : la réponse initiale est rejouée, sans nouvel effet.
- Même clé et corps différent : erreur `409 IDEMPOTENCY_KEY_REUSED`.
- Les clés sont conservées 24 heures.
- Les clés de la complétion du panier sont notées dans la table CHECKOUT_REQUEST du module order (modelisation.md, section 13).

### 2.4 Concurrence optimiste (API admin)

- Les ressources modifiables renvoient un en-tête `ETag`.
- Les `PATCH` et `DELETE` admin exigent `If-Match` avec cet `ETag`. S'il ne correspond plus : `412 PRECONDITION_FAILED`, il faut relire la ressource avant de réessayer.

### 2.5 Authentification et autorisations

| API | Mécanisme | Détails |
|---|---|---|
| `store`, visiteur | Aucun, ou jeton de panier | Le panier invité est identifié par son `id`, imprévisible, renvoyé à la création |
| `store`, client connecté | Jeton porteur (`Authorization: Bearer ...`) | Session client, durée courte, renouvelable |
| `admin` | Jeton porteur avec rôles | Rôles proposés : `admin`, `catalog_manager`, `order_manager` |
| Apps tierces (N8) | Jeton d'app avec permissions | Permissions par ressource, par exemple `orders:read`, `products:write` |
| Webhooks entrants | Signature Stripe | Pas de jeton : la signature de chaque requête est vérifiée |

### 2.6 Codes HTTP utilisés

| Code | Usage |
|---|---|
| 200 | Lecture ou modification réussie |
| 201 | Création réussie (en-tête `Location`) |
| 202 | Demande acceptée, traitement asynchrone (par exemple un remboursement en cours chez Stripe) |
| 204 | Suppression réussie |
| 400, 401, 403, 404, 409, 412, 422, 429 | Erreurs, détaillées en section 9 |
| 500, 503 | Erreur serveur ou dépendance indisponible |

---

## 3. API publique (store)

Utilisée par la vitrine. Tout ce qui est en lecture est accessible sans compte ; le panier fonctionne en invité.

### 3.1 Endpoints

| Méthode | Chemin | Rôle | Niveau |
|---|---|---|---|
| GET | `/store/v1/products` | Liste des produits publiés (filtres : catégorie, recherche simple) | N0 |
| GET | `/store/v1/products/{id_or_slug}` | Fiche produit avec variantes et prix du canal | N0 |
| GET | `/store/v1/categories` | Arborescence des catégories | N1 |
| POST | `/store/v1/carts` | Créer un panier | N0 |
| GET | `/store/v1/carts/{cart_id}` | Lire un panier et ses totaux | N0 |
| POST | `/store/v1/carts/{cart_id}/lines` | Ajouter une variante | N0 |
| PATCH | `/store/v1/carts/{cart_id}/lines/{line_id}` | Changer une quantité | N2 |
| DELETE | `/store/v1/carts/{cart_id}/lines/{line_id}` | Retirer une ligne | N2 |
| PATCH | `/store/v1/carts/{cart_id}` | E-mail (N0), adresses de livraison et de facturation (N2) | N0, N2 |
| POST | `/store/v1/carts/{cart_id}/promotions` | Appliquer un code promo | N5 |
| POST | `/store/v1/carts/{cart_id}/complete` | Valider le panier : crée la commande et l'intention de paiement (idempotent ; sans e-mail sur le panier, `422 VALIDATION_ERROR` sur le champ `email`) | N0 |
| GET | `/store/v1/orders/{order_id}` | Suivi d'une commande (client connecté ou lien signé) | N2 |
| POST | `/store/v1/customers` | Créer un compte client | N2 |
| POST | `/store/v1/auth/token` | Se connecter, obtenir un jeton | N2 |
| GET | `/store/v1/customers/me` | Profil du client connecté | N2 |
| GET | `/store/v1/customers/me/orders` | Commandes du client connecté | N2 |
| POST | `/store/v1/customers/me/addresses` | Ajouter une adresse | N2 |
| GET | `/store/v1/services/{variant_id}/slots` | Créneaux disponibles d'une prestation | N6 |
| GET | `/store/v1/customers/me/entitlements` | Mes accès : téléchargements, clés de licence, contenus en ligne | N6 |
| GET | `/store/v1/entitlements/{entitlement_id}/download` | Lien de téléchargement signé et temporaire (redirection) | N6 |
| GET | `/store/v1/customers/me/bookings` | Mes rendez-vous | N6 |
| POST | `/store/v1/bookings/{booking_id}/cancel` | Annuler un rendez-vous dans les délais | N6 |
| GET | `/store/v1/customers/me/subscriptions` | Mes abonnements | N6b |
| POST | `/store/v1/subscriptions/{subscription_id}/cancel` | Résilier (à la fin de la période en cours) | N6b |
| POST | `/store/v1/subscriptions/{subscription_id}/pause` et `/resume` | Mettre en pause, reprendre | N6b |
| POST | `/store/v1/subscriptions/{subscription_id}/payment-method` | Changer de moyen de paiement (via Stripe) | N6b |
| GET | `/store/v1/legal-texts?kind=...&locale=fr-FR` | Version en vigueur d'un texte juridique à afficher (renonciation, conditions d'abonnement, CGV) | N6 |

**Types de produits dans l'API store** (voir modelisation.md, section 5) :

- La fiche produit renvoie pour chaque variante son `delivery_method` (`shipment`, `download`, `license_key`, `online_access`, `service`), ses plans d'abonnement éventuels et, pour une prestation, sa durée et son lieu.
- `POST .../lines` accepte en plus `selling_plan_id` (achat en abonnement) et `slot_id` (créneau choisi pour une prestation).
- Le panier indique `requires_shipping` (au moins une ligne `shipment`) et `requires_withdrawal_waiver` (au moins une ligne numérique ou de prestation). L'adresse de livraison n'est exigée que si `requires_shipping` vaut `true`.
- `POST .../complete` reçoit, quand `requires_withdrawal_waiver` vaut `true`, le choix du client et les accords donnés, avec la version des textes affichés :

```json
{
  "withdrawal_choice": "immediate_access",
  "consents": [
    { "kind": "withdrawal_waiver_digital", "text_version": "2026-12-v1" }
  ]
}
```

  - `immediate_access` exige l'accord correspondant (sinon `422 WITHDRAWAL_CONSENT_REQUIRED`) ; `deferred_access` ne demande pas d'accord et l'accès s'ouvre à la fin du délai de 14 jours.
  - Une version de texte qui n'est plus en vigueur renvoie `409 LEGAL_TEXT_OUTDATED` : la vitrine recharge le texte et le réaffiche.
  - Pour un abonnement, la réponse contient de quoi enregistrer le moyen de paiement chez Stripe et démarrer l'abonnement.
- Le backend détermine lui-même le pays retenu pour la TVA et ses preuves (pays de facturation, pays de la carte renvoyé par Stripe, adresse IP) : la vitrine ne les envoie pas.

### 3.2 Exemple : ajouter une ligne au panier

```http
POST /store/v1/carts/cart_01JF8X2K9Q/lines
Content-Type: application/json
Idempotency-Key: 6f1c2a4e-1b7d-4a55-9f0e-1a2b3c4d5e6f

{ "variant_id": "var_01JF7ZQ3MB", "quantity": 2 }
```

```http
HTTP/1.1 201 Created
Location: /store/v1/carts/cart_01JF8X2K9Q/lines/line_01JF8X4T2C
```

```json
{
  "id": "cart_01JF8X2K9Q",
  "status": "active",
  "currency": "EUR",
  "lines": [
    {
      "id": "line_01JF8X4T2C",
      "variant_id": "var_01JF7ZQ3MB",
      "title": "T-shirt coton bio - M - Bleu",
      "quantity": 2,
      "unit_price": { "amount": 2990, "currency": "EUR" },
      "total": { "amount": 5980, "currency": "EUR" }
    }
  ],
  "totals": {
    "subtotal": { "amount": 5980, "currency": "EUR" },
    "discount_total": { "amount": 0, "currency": "EUR" },
    "tax_total": { "amount": 0, "currency": "EUR" },
    "shipping_total": { "amount": 0, "currency": "EUR" },
    "total": { "amount": 5980, "currency": "EUR" }
  }
}
```

### 3.3 Exemple : valider le panier

```http
POST /store/v1/carts/cart_01JF8X2K9Q/complete
Idempotency-Key: 9b8e7d6c-5a4b-4c3d-8e2f-0a1b2c3d4e5f
```

```json
{
  "order": {
    "id": "ord_01JF8Y0A7N",
    "number": "CH-000123",
    "status": "pending_payment",
    "total": { "amount": 5980, "currency": "EUR" }
  },
  "payment": {
    "provider": "stripe",
    "client_secret": "pi_..._secret_..."
  }
}
```

La vitrine confirme ensuite le paiement avec Stripe.js. La commande passe à `paid` **uniquement** à la réception du webhook Stripe (section 7), jamais sur la seule réponse du navigateur.

### 3.4 Extrait OpenAPI

```yaml
openapi: 3.1.0
info:
  title: CommerceHub Store API
  version: 1.0.0
paths:
  /store/v1/carts/{cart_id}/lines:
    post:
      summary: Ajouter une variante au panier
      parameters:
        - name: cart_id
          in: path
          required: true
          schema: { type: string }
        - name: Idempotency-Key
          in: header
          required: false
          schema: { type: string, maxLength: 255 }
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [variant_id, quantity]
              properties:
                variant_id: { type: string }
                quantity: { type: integer, minimum: 1, maximum: 999 }
      responses:
        "201":
          description: Panier mis à jour
          content:
            application/json:
              schema: { $ref: "#/components/schemas/Cart" }
        "404":
          $ref: "#/components/responses/Problem"
        "409":
          $ref: "#/components/responses/Problem"
components:
  schemas:
    Money:
      type: object
      required: [amount, currency]
      properties:
        amount: { type: integer, description: "Unités mineures (centimes)" }
        currency: { type: string, pattern: "^[A-Z]{3}$" }
```

---

## 4. API d'administration (admin)

Utilisée par le back-office. Chaque endpoint exige un jeton admin et le rôle adapté.

| Ressource | Endpoints principaux | Rôle requis | Niveau |
|---|---|---|---|
| Produits | `GET/POST /admin/v1/products`, `GET/PATCH/DELETE /admin/v1/products/{id}` | `catalog_manager` | N1 |
| Variantes | `POST /admin/v1/products/{id}/variants`, `PATCH/DELETE /admin/v1/variants/{id}` | `catalog_manager` | N1 |
| Catégories | `GET/POST /admin/v1/categories`, `PATCH/DELETE /admin/v1/categories/{id}` | `catalog_manager` | N1 |
| Médias | `POST /admin/v1/products/{id}/media` (téléversement vers R2) | `catalog_manager` | N1 |
| Prix | `GET/POST /admin/v1/price-lists`, `PUT /admin/v1/price-lists/{id}/prices` | `catalog_manager` | N0 (minimal), N5 |
| Promotions | `GET/POST /admin/v1/promotions`, `PATCH/DELETE /admin/v1/promotions/{id}` | `catalog_manager` | N5 |
| Entrepôts | `GET/POST /admin/v1/warehouses` | `admin` | N4 |
| Stock | `GET /admin/v1/stock-levels`, `POST /admin/v1/stock-levels/{id}/adjustments` | `order_manager` | N4 |
| Commandes | `GET /admin/v1/orders`, `GET /admin/v1/orders/{id}`, `POST /admin/v1/orders/{id}/cancel` | `order_manager` | N1 (lecture), N3 |
| Paiements | `POST /admin/v1/payments/{id}/capture`, `POST /admin/v1/payments/{id}/refunds` | `order_manager` | N3 |
| Expéditions | `POST /admin/v1/orders/{id}/fulfillments`, `PATCH /admin/v1/fulfillments/{id}` | `order_manager` | N6 |
| Retours | `POST /admin/v1/orders/{id}/returns`, `POST /admin/v1/returns/{id}/receive` | `order_manager` | N6 |
| Clients | `GET /admin/v1/customers`, `GET /admin/v1/customers/{id}` | `order_manager` | N2 |
| Canaux | `GET/POST /admin/v1/channels` | `admin` | N7 |
| Abonnements webhooks | `GET/POST /admin/v1/webhook-subscriptions`, `DELETE .../{id}` | `admin` | N8 |
| Apps | `GET/POST /admin/v1/apps`, `POST /admin/v1/apps/{id}/tokens` | `admin` | N8 |
| Supervision outbox | `GET /admin/v1/outbox?status=failed`, `POST /admin/v1/outbox/{id}/retry` | `admin` | N3 |
| Fichiers et contenus numériques | `GET/POST /admin/v1/variants/{id}/digital-assets` (téléversement privé vers R2, ou référence d'un contenu LearnHub), `DELETE /admin/v1/digital-assets/{id}` | `catalog_manager` | N6 |
| Clés de licence | `POST /admin/v1/variants/{id}/license-keys` (import par lot), `GET /admin/v1/variants/{id}/license-keys?status=available` | `catalog_manager` | N6 |
| Accès clients | `GET /admin/v1/entitlements`, `POST /admin/v1/entitlements/{id}/revoke`, `POST /admin/v1/entitlements/{id}/extend` | `order_manager` | N6 |
| Prestations | `PUT /admin/v1/variants/{id}/service-offering`, `GET/POST /admin/v1/service-offerings/{id}/slots` | `catalog_manager` | N6 |
| Rendez-vous | `GET /admin/v1/bookings`, `POST /admin/v1/bookings/{id}/confirm`, `.../complete`, `.../cancel`, `.../no-show` | `order_manager` | N6 |
| Plans d'abonnement | `GET/POST /admin/v1/variants/{id}/selling-plans`, `PATCH /admin/v1/selling-plans/{id}` | `catalog_manager` | N6b |
| Abonnements | `GET /admin/v1/subscriptions`, `GET /admin/v1/subscriptions/{id}`, `POST /admin/v1/subscriptions/{id}/cancel` | `order_manager` | N6b |
| Textes juridiques | `GET /admin/v1/legal-texts`, `POST /admin/v1/legal-texts` (nouvelle version, jamais de modification d'une version publiée) | `admin` | N6 |
| Suivi du seuil de TVA | `GET /admin/v1/reports/vat-cross-border?year=2026` (ventes aux particuliers d'autres pays de l'UE, par rapport au seuil de 10 000 €) | `admin` | N5 |

Exemple : un ajustement de stock est une **action** (`POST .../adjustments` avec une quantité et un motif), pas une modification directe de la quantité. Chaque mouvement reste ainsi traçable.

```json
{ "delta": -3, "reason": "casse", "reference": "inventaire-2026-12" }
```

---

## 5. Interfaces publiques des modules

À l'intérieur du backend, un module n'appelle un autre module **que** par son interface publique (`public.py`). Aucun module n'importe les modèles, les repositories ou les tables d'un autre (règle vérifiée par import-linter, voir architecture.md, section 8).

### 5.1 Règles

- Les interfaces échangent des **DTO immuables** (dataclasses `frozen` ou modèles Pydantic), jamais des objets ORM.
- Les identifiants passent sous forme de valeurs typées (`VariantId`, `OrderId`...), pas de chaînes nues.
- Les échecs métier sont des **exceptions de domaine** nommées (`OutOfStock`, `InvalidTransition`...), traduites en erreurs HTTP par la couche API (section 9).
- Une interface synchrone ne sert que si l'appelant a besoin de la réponse **tout de suite**. Sinon, on publie un événement (section 6).
- Toute méthode qui modifie l'état accepte une clé d'idempotence quand l'appel peut être rejoué.

### 5.2 Diagramme des interfaces (Mermaid)

```mermaid
classDiagram
    direction LR

    class CatalogService {
        <<interface>>
        +get_variant(variant_id) VariantView
        +get_variants(variant_ids) list~VariantView~
        +is_sellable(variant_id, channel_id) bool
    }
    class PricingService {
        <<interface>>
        +price_for(variant_id, quantity, context) Money
        +price_cart(lines, context) PricedLines
    }
    class InventoryService {
        <<interface>>
        +availability(variant_id) int
        +reserve(variant_id, quantity, holder, ttl) ReservationId
        +release(reservation_id) None
        +commit(reservation_id) None
    }
    class PromotionService {
        <<interface>>
        +apply(code, priced_lines, context) Adjustments
    }
    class TaxService {
        <<interface>>
        +compute(priced_lines, address) TaxLines
    }
    class CartService {
        <<interface>>
        +get_cart(cart_id) CartView
        +mark_completed(cart_id, order_id) None
    }
    class OrderService {
        <<interface>>
        +place_order(cart_view, idempotency_key) OrderView
        +mark_paid(order_id, payment_ref) None
        +cancel(order_id, reason) None
        +get_order(order_id) OrderView
    }
    class PaymentService {
        <<interface>>
        +create_intent(order_id, amount, idempotency_key) PaymentIntentView
        +capture(payment_id, amount) None
        +refund(payment_id, amount, reason, idempotency_key) RefundView
    }
    class FulfillmentService {
        <<interface>>
        +create_fulfillment(order_id, lines, warehouse_id) FulfillmentView
    }
    class NotificationService {
        <<interface>>
        +send(template, recipient, data) None
    }

    CartService ..> CatalogService : lit les variantes
    CartService ..> PricingService : calcule les prix
    CartService ..> PromotionService : applique les codes
    CartService ..> TaxService : calcule les taxes
    CartService ..> InventoryService : réserve le stock
    OrderService ..> PaymentService : crée l'intention
    FulfillmentService ..> InventoryService : sort le stock
```

Les flèches en pointillés indiquent une dépendance d'appel. Les dépendances inverses (par exemple le paiement qui informe la commande) passent par des événements, ce qui évite les cycles entre modules.

### 5.3 Exemple en Python : l'interface du module inventory

```python
# src/commercehub/modules/inventory/public.py
from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol

from commercehub.shared.ids import CartId, OrderId, ReservationId, VariantId


@dataclass(frozen=True)
class Holder:
    """Qui détient la réservation : un panier ou une commande."""
    cart_id: CartId | None = None
    order_id: OrderId | None = None


class OutOfStock(Exception):
    """Quantité disponible insuffisante pour la variante demandée."""


class InventoryService(Protocol):
    def availability(self, variant_id: VariantId) -> int: ...

    def reserve(
        self,
        variant_id: VariantId,
        quantity: int,
        holder: Holder,
        ttl: timedelta = timedelta(minutes=15),
    ) -> ReservationId:
        """Réserve du stock ou lève OutOfStock. Idempotent pour un même holder et une même variante."""
        ...

    def release(self, reservation_id: ReservationId) -> None: ...

    def commit(self, reservation_id: ReservationId) -> None:
        """Transforme la réservation en sortie de stock définitive (à l'expédition)."""
        ...
```

### 5.4 Les objets d'échange (DTO)

Les DTO sont définis dans le `public.py` de leur module et ne contiennent que des types simples, des identifiants typés et des value objects partagés (`Money`). Ils sont immuables et ne portent aucune logique métier.

```mermaid
classDiagram
    direction LR

    class Money {
        <<value object>>
        +int amount
        +str currency
    }

    class VariantView {
        <<dto>>
        +VariantId variant_id
        +ProductId product_id
        +str sku
        +str title
        +dict option_values
        +bool is_published
    }

    class PricingContext {
        <<dto>>
        +str currency
        +Optional~ChannelId~ channel_id
        +Optional~str~ customer_group
    }
    class PricedLine {
        <<dto>>
        +str line_ref
        +VariantId variant_id
        +int quantity
        +Money unit_price
        +Money total
    }
    class PricedLines {
        <<dto>>
        +list~PricedLine~ lines
        +Money subtotal
    }

    class Adjustment {
        <<dto>>
        +str line_ref
        +str kind
        +Money amount
        +Optional~PromotionId~ promotion_id
    }
    class Adjustments {
        <<dto>>
        +list~Adjustment~ items
        +Money discount_total
    }

    class TaxLine {
        <<dto>>
        +str line_ref
        +Decimal rate
        +Money amount
    }
    class TaxLines {
        <<dto>>
        +list~TaxLine~ items
        +Money tax_total
    }

    class Holder {
        <<dto>>
        +Optional~CartId~ cart_id
        +Optional~OrderId~ order_id
    }

    class CartLineView {
        <<dto>>
        +LineId line_id
        +VariantId variant_id
        +int quantity
        +Money unit_price
    }
    class CartView {
        <<dto>>
        +CartId cart_id
        +Optional~CustomerId~ customer_id
        +str currency
        +str email
        +list~CartLineView~ lines
        +Money total
    }

    class OrderLineView {
        <<dto>>
        +LineId line_id
        +VariantId variant_id
        +str sku
        +int quantity
        +Money unit_price
    }
    class OrderView {
        <<dto>>
        +OrderId order_id
        +str number
        +OrderStatus status
        +str currency
        +list~OrderLineView~ lines
        +Money total
    }

    class PaymentIntentView {
        <<dto>>
        +PaymentId payment_id
        +str provider_ref
        +str client_secret
        +Money amount
    }
    class RefundView {
        <<dto>>
        +RefundId refund_id
        +PaymentId payment_id
        +Money amount
        +str status
    }

    class FulfillmentLineView {
        <<dto>>
        +LineId order_line_id
        +int quantity
    }
    class FulfillmentView {
        <<dto>>
        +FulfillmentId fulfillment_id
        +OrderId order_id
        +list~FulfillmentLineView~ lines
        +Optional~str~ tracking_number
    }

    PricedLines *-- PricedLine
    Adjustments *-- Adjustment
    TaxLines *-- TaxLine
    CartView *-- CartLineView
    OrderView *-- OrderLineView
    FulfillmentView *-- FulfillmentLineView
    PricedLine --> Money
    CartView --> Money
    OrderView --> Money
```

| Interface | Reçoit | Renvoie |
|---|---|---|
| CatalogService | identifiants de variantes, canal | VariantView, list[VariantView], bool |
| PricingService | variante, quantité, PricingContext ; lignes de panier | Money, PricedLines |
| PromotionService | code, PricedLines, PricingContext | Adjustments |
| TaxService | PricedLines, adresse | TaxLines |
| InventoryService | variante, quantité, Holder, durée | ReservationId, int |
| CartService | identifiant de panier | CartView |
| OrderService | CartView, clé d'idempotence ; identifiant de commande | OrderView |
| PaymentService | commande, montant, clé d'idempotence | PaymentIntentView, RefundView |
| FulfillmentService | commande, lignes, entrepôt | FulfillmentView |
| NotificationService | gabarit, destinataire, données | rien (appelé par le worker) |

`line_ref` relie une ligne entre les DTO de prix, de remise et de taxe au sein d'un même calcul, sans dépendre de l'identifiant de stockage de la ligne.

### 5.5 Les exceptions de domaine par module

Chaque module déclare ses exceptions dans son `public.py`. La couche API les traduit en erreurs HTTP au format de la section 9.

| Module | Exception | Cas | Code API | HTTP |
|---|---|---|---|---|
| catalog | `VariantNotFound` | Variante inconnue | `NOT_FOUND` | 404 |
| catalog | `VariantNotSellable` | Variante non publiée ou absente du canal | `VARIANT_NOT_SELLABLE` | 409 |
| pricing | `PriceNotFound` | Aucun prix pour cette variante, cette devise et ce canal | `PRICE_NOT_FOUND` | 409 |
| inventory | `OutOfStock` | Quantité disponible insuffisante | `OUT_OF_STOCK` | 409 |
| inventory | `ReservationNotFound` | Réservation inconnue | `NOT_FOUND` | 404 |
| inventory | `ReservationExpired` | Réservation expirée avant validation | `RESERVATION_EXPIRED` | 409 |
| promotion | `PromotionNotApplicable` | Code inconnu, expiré, épuisé ou non cumulable | `PROMOTION_NOT_APPLICABLE` | 409 |
| tax | `TaxCalculationUnavailable` | Stripe Tax injoignable | `TAX_UNAVAILABLE` | 503 |
| cart | `CartNotFound` | Panier inconnu | `NOT_FOUND` | 404 |
| cart | `CartNotActive` | Panier déjà validé ou expiré | `CART_NOT_ACTIVE` | 409 |
| cart | `CartEmpty` | Validation d'un panier sans ligne | `CART_EMPTY` | 409 |
| order | `OrderNotFound` | Commande inconnue | `NOT_FOUND` | 404 |
| order | `InvalidTransition` | Changement de statut interdit | `INVALID_TRANSITION` | 409 |
| payment | `PaymentNotFound` | Paiement inconnu | `NOT_FOUND` | 404 |
| payment | `RefundExceedsCaptured` | Remboursement supérieur au montant capturé | `REFUND_EXCEEDS_CAPTURED` | 409 |
| payment | `PaymentProviderUnavailable` | Stripe injoignable | `PAYMENT_PROVIDER_UNAVAILABLE` | 503 |
| payment | `InvalidWebhookSignature` | Webhook entrant à la signature absente ou fausse | `INVALID_SIGNATURE` | 400 |
| fulfillment | `FulfillmentExceedsOrdered` | Quantité expédiée supérieure à la quantité commandée | `FULFILLMENT_EXCEEDS_ORDERED` | 409 |
| fulfillment | `ReturnExceedsShipped` | Quantité retournée supérieure à la quantité expédiée | `RETURN_EXCEEDS_SHIPPED` | 409 |
| notification | aucune | Les échecs d'envoi sont rejoués par le worker, sans remonter à l'appelant | | |

Toutes ces exceptions héritent d'une classe commune `DomainError` (dans `shared/`), ce qui permet à la couche API de les traduire en un seul endroit.

### 5.6 Interfaces des modules entitlement, booking et subscription

Ces trois modules s'ajoutent aux dix précédents pour couvrir les produits numériques, les prestations de service (N6) et les abonnements (N6b). Ils ne sont pas appelés par la commande : comme fulfillment pour les colis, **chacun écoute `order.paid` et livre les lignes de son mode de livraison** (chorégraphie), ce qui évite un module central qui connaîtrait tous les types de produits.

```mermaid
classDiagram
    direction LR

    class EntitlementService {
        <<interface>>
        +grant_for_order_line(order_line, customer_id) list~EntitlementView~
        +list_for_customer(customer_id) list~EntitlementView~
        +download_link(entitlement_id, customer_id) DownloadLink
        +revoke(entitlement_id, reason) None
        +extend(entitlement_id, until) None
        +activate_due(now) list~EntitlementView~
    }
    class BookingService {
        <<interface>>
        +available_slots(variant_id, period) list~SlotView~
        +hold_slot(slot_id, cart_id) None
        +request_for_order_line(order_line, customer_id, slot_id) BookingView
        +confirm(booking_id, slot_id) None
        +cancel(booking_id, reason) None
    }
    class SubscriptionService {
        <<interface>>
        +plans_for_variant(variant_id) list~SellingPlanView~
        +start(order_id, selling_plan_id, customer_id) SubscriptionView
        +record_cycle(provider_invoice) SubscriptionCycleView
        +cancel(subscription_id, at_period_end) None
        +pause(subscription_id) None
        +resume(subscription_id) None
    }

    class EntitlementView {
        <<dto>>
        +EntitlementId entitlement_id
        +str kind
        +str status
        +str product_title
        +Optional~str~ license_key_masked
        +Optional~str~ access_url
        +Optional~int~ downloads_left
        +Optional~datetime~ expires_at
    }
    class DownloadLink {
        <<dto>>
        +str url
        +datetime expires_at
    }
    class SlotView {
        <<dto>>
        +SlotId slot_id
        +datetime starts_at
        +datetime ends_at
        +int remaining
    }
    class BookingView {
        <<dto>>
        +BookingId booking_id
        +str status
        +Optional~datetime~ starts_at
        +str location_mode
    }
    class SellingPlanView {
        <<dto>>
        +SellingPlanId selling_plan_id
        +str interval
        +int interval_count
        +int trial_days
        +Money amount
    }
    class SubscriptionView {
        <<dto>>
        +SubscriptionId subscription_id
        +str status
        +datetime current_period_end
        +bool cancel_at_period_end
    }
    class SubscriptionCycleView {
        <<dto>>
        +str invoice_ref
        +str status
        +Optional~OrderId~ order_id
    }

    EntitlementService ..> EntitlementView
    EntitlementService ..> DownloadLink
    BookingService ..> SlotView
    BookingService ..> BookingView
    SubscriptionService ..> SellingPlanView
    SubscriptionService ..> SubscriptionView
    SubscriptionService ..> SubscriptionCycleView
```

| Module | Exception | Cas | Code API | HTTP |
|---|---|---|---|---|
| entitlement | `LicenseKeysExhausted` | Plus aucune clé disponible pour la variante | `LICENSE_KEYS_EXHAUSTED` | 409 |
| entitlement | `DownloadLimitReached` | Nombre maximal de téléchargements atteint | `DOWNLOAD_LIMIT_REACHED` | 403 |
| entitlement | `EntitlementNotActive` | Accès expiré ou révoqué | `ENTITLEMENT_NOT_ACTIVE` | 403 |
| booking | `SlotUnavailable` | Créneau complet, passé ou trop proche | `SLOT_UNAVAILABLE` | 409 |
| booking | `BookingNotCancelable` | Annulation hors délai ou rendez-vous déjà passé | `BOOKING_NOT_CANCELABLE` | 409 |
| subscription | `SubscriptionNotActive` | Action impossible dans le statut actuel de l'abonnement | `SUBSCRIPTION_NOT_ACTIVE` | 409 |
| order | `WithdrawalConsentRequired` | Accès immédiat demandé sans l'accord exprès du client | `WITHDRAWAL_CONSENT_REQUIRED` | 422 |
| order | `LegalTextOutdated` | L'accord porte sur une version de texte qui n'est plus en vigueur | `LEGAL_TEXT_OUTDATED` | 409 |

---

## 6. Événements de domaine

### 6.1 Enveloppe commune

Tous les événements, internes ou envoyés par webhook sortant, partagent la même enveloppe :

```json
{
  "id": "evt_01JF8Y3D5R",
  "type": "order.paid",
  "version": 1,
  "occurred_at": "2026-12-19T10:42:07Z",
  "module": "order",
  "aggregate_id": "ord_01JF8Y0A7N",
  "correlation_id": "req_01JF8Y0A2B",
  "payload": {
    "order_id": "ord_01JF8Y0A7N",
    "number": "CH-000123",
    "payment_id": "pay_01JF8Y1C4D",
    "total": { "amount": 5980, "currency": "EUR" },
    "customer_email": "client@example.com"
  }
}
```

| Champ | Rôle |
|---|---|
| `id` | Identifiant unique, sert à dédupliquer |
| `type` | `<module>.<fait au passé>`, en minuscules : `order.paid`, `stock.reserved` |
| `version` | Version du schéma du `payload` ; un changement incompatible crée une nouvelle version |
| `occurred_at` | Moment où le fait s'est produit |
| `module`, `aggregate_id` | Qui a produit l'événement et sur quel agrégat |
| `correlation_id` | Relie l'événement à la requête ou à l'événement qui l'a causé |
| `payload` | Les données du fait, suffisantes pour que les consommateurs n'aient pas à rappeler le producteur dans les cas courants |

### 6.2 Garanties de livraison

- **Au moins une fois** : un événement peut être livré plusieurs fois (voir l'outbox, architecture.md, section 3.2).
- **Consommateurs idempotents** : chaque consommateur note les `id` déjà traités (table `processed_events` par module) et ignore les doublons.
- **Ordre garanti par agrégat seulement** : deux événements d'une même commande arrivent dans l'ordre ; deux commandes différentes, non.
- **Pas de données sensibles** dans les événements : jamais de donnée de carte, et le minimum de données personnelles.

### 6.3 Catalogue des événements

| Type | Producteur | Contenu principal | Consommateurs | Niveau |
|---|---|---|---|---|
| `product.published` | catalog | product_id, variantes | recherche (N9), volet data | N1 |
| `product.updated` | catalog | product_id, champs modifiés | recherche (N9) | N1 |
| `cart.completed` | cart | cart_id, order_id | volet data | N2 |
| `order.placed` | order | order_id, lignes, totaux, email | inventory (réservation), volet data | N0 |
| `order.paid` | order | order_id, kind, lignes avec leur `delivery_method`, payment_id, total | notification (e-mail), inventory, fulfillment (N6), entitlement (N6), booking (N6), subscription (N6b), volet data | N0 |
| `order.canceled` | order | order_id, motif | inventory (libération), payment (remboursement), notification | N3 |
| `payment.succeeded` | payment | payment_id, order_id, montant | order (passe à payée) | N0 |
| `payment.failed` | payment | payment_id, order_id, motif | order, notification | N3 |
| `refund.succeeded` | payment | refund_id, payment_id, montant | order, notification, volet data | N3 |
| `stock.reserved` | inventory | reservation_id, variant_id, quantité | volet data | N4 |
| `stock.released` | inventory | reservation_id, motif (expiration, annulation) | volet data | N4 |
| `stock.low` | inventory | variant_id, disponible, seuil | notification (back-office) | N4 |
| `promotion.applied` | promotion | promotion_id, order_id, montant | volet data | N5 |
| `fulfillment.shipped` | fulfillment | fulfillment_id, order_id, suivi | order, notification, volet data | N6 |
| `return.received` | fulfillment | return_id, lignes | payment (remboursement), inventory (remise en stock) | N6 |
| `entitlement.granted` | entitlement | entitlement_id, kind, customer_id, order_line_id, fournisseur externe éventuel | notification (liens, clé), LearnHub (ouverture de l'accès pour `online_access`), volet data | N6 |
| `entitlement.activated` | entitlement | entitlement_id, après la fin du délai de rétractation (accès différé) | notification (accès disponible), LearnHub, volet data | N6 |
| `entitlement.revoked` | entitlement | entitlement_id, motif (remboursement, fin d'abonnement) | LearnHub (fermeture de l'accès), notification, volet data | N6 |
| `booking.requested` | booking | booking_id, order_line_id, créneau éventuel | notification (back-office et client) | N6 |
| `booking.confirmed` | booking | booking_id, starts_at, lieu | notification (confirmation et rappel) | N6 |
| `booking.completed` | booking | booking_id | volet data | N6 |
| `booking.canceled` | booking | booking_id, motif | payment (remboursement éventuel), notification | N6 |
| `subscription.created` | subscription | subscription_id, plan, customer_id | notification, volet data | N6b |
| `subscription.renewed` | subscription | subscription_id, cycle, order_id de renouvellement | entitlement (prolongation), notification, volet data | N6b |
| `subscription.payment_failed` | subscription | subscription_id, cycle, tentative | notification (relance), volet data | N6b |
| `subscription.canceled` | subscription | subscription_id, fin d'accès | entitlement (révocation en fin de période), notification, volet data | N6b |

Les événements financiers (`invoice.issued`, `credit_note.issued`, `payment.settled`, `payout.paid`, `payout.failed`, `order.revenue_recognized`) sont décrits en section 13.1.

### 6.4 Qui écoute quoi (Mermaid)

```mermaid
flowchart LR
    subgraph Producteurs
        ORD["order"]
        PAY["payment"]
        INV["inventory"]
        FUL["fulfillment"]
        CAT["catalog"]
    end

    E1(["order.placed"])
    E2(["order.paid"])
    E3(["payment.succeeded"])
    E4(["order.canceled"])
    E5(["fulfillment.shipped"])
    E6(["product.published"])

    subgraph Consommateurs
        INVc["inventory"]
        ORDc["order"]
        NOT["notification"]
        DATA["volet data"]
        SRCH["recherche (N9)"]
        PAYc["payment"]
        ENTc["entitlement (N6)"]
        BKGc["booking (N6)"]
        FULc["fulfillment (N6)"]
        LH["LearnHub (N6)"]
    end
    E7(["entitlement.granted"])

    ORD --> E1 --> INVc
    E1 --> DATA
    PAY --> E3 --> ORDc
    ORD --> E2 --> NOT
    E2 --> DATA
    E2 --> ENTc
    E2 --> BKGc
    E2 --> FULc
    ENTc --> E7 --> LH
    ORD --> E4 --> INVc
    E4 --> PAYc
    E4 --> NOT
    FUL --> E5 --> ORDc
    E5 --> NOT
    CAT --> E6 --> SRCH
```

### 6.5 Schéma JSON d'un événement (exemple)

Chaque type d'événement a son schéma, versionné, dans `docs/events/<type>.v<version>.json` :

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "commercehub/events/order.paid.v1.json",
  "type": "object",
  "required": ["order_id", "number", "payment_id", "total"],
  "properties": {
    "order_id": { "type": "string" },
    "number": { "type": "string" },
    "payment_id": { "type": "string" },
    "total": {
      "type": "object",
      "required": ["amount", "currency"],
      "properties": {
        "amount": { "type": "integer", "minimum": 0 },
        "currency": { "type": "string", "pattern": "^[A-Z]{3}$" }
      }
    },
    "customer_email": { "type": "string", "format": "email" }
  },
  "additionalProperties": false
}
```

---

## 7. Webhooks entrants (Stripe)

### 7.1 Traitement

```
Stripe --POST /webhooks/stripe--> 1. vérifier la signature (en-tête Stripe-Signature)
                                  2. dédupliquer par id d'événement Stripe
                                  3. traduire en commande interne du module payment
                                  4. répondre 2xx vite ; le travail lourd passe par l'outbox
```

- Une signature invalide renvoie `400` (`INVALID_SIGNATURE`) et rien n'est traité.
- Les événements traités sont notés dans la table PROCESSED_WEBHOOK du module payment (modelisation.md, section 13).
- Un événement déjà traité renvoie `200` sans effet.
- Un événement non géré renvoie `200` et est ignoré, pour que Stripe ne le renvoie pas indéfiniment.
- La version d'API Stripe est figée dans la configuration du compte et dans le code.

### 7.2 Événements gérés

| Événement Stripe | Effet dans CommerceHub | Niveau |
|---|---|---|
| `payment_intent.succeeded` | Paiement `captured`, publication de `payment.succeeded` | N0 |
| `payment_intent.payment_failed` | Paiement `failed`, publication de `payment.failed` | N3 |
| `payment_intent.amount_capturable_updated` | Paiement `authorized` (capture différée) | N3 |
| `payment_intent.canceled` | Paiement `canceled` | N3 |
| `charge.refunded` | Remboursement confirmé, publication de `refund.succeeded` | N3 |

| `invoice.paid` | Cycle d'abonnement payé : SUBSCRIPTION_CYCLE `paid`, commande de renouvellement, `subscription.renewed` | N6b |
| `invoice.payment_failed` | Cycle impayé : abonnement `past_due`, `subscription.payment_failed` | N6b |
| `customer.subscription.updated` | Synchronisation du statut et de la période en cours | N6b |
| `customer.subscription.deleted` | Abonnement `canceled`, `subscription.canceled` | N6b |

Les noms et le contenu exacts des événements Stripe sont à vérifier dans la documentation de la version d'API utilisée, au moment de N0, de N3 et de N6b. Les événements liés aux commissions et aux virements sont décrits en section 13.5. Ceux des moyens de paiement (virement du client, portefeuilles) sont en section 14.4.

---

## 8. Webhooks sortants (N8)

- **Abonnement** : une app ou un administrateur s'abonne à une liste de types d'événements, avec une URL HTTPS de destination.
- **Contenu** : l'enveloppe d'événement de la section 6.1, à l'identique.
- **Signature** : en-tête `X-CommerceHub-Signature: t=<horodatage>,v1=<HMAC-SHA256>`, calculée avec le secret de l'abonnement sur `<horodatage>.<corps>`. Le destinataire refuse un horodatage trop ancien (5 minutes) pour éviter le rejeu.
- **Nouvelles tentatives** : en cas d'échec, nouvel essai avec délai croissant (1 min, 5 min, 30 min, 2 h, 6 h), puis abonnement marqué en erreur et visible dans l'admin.
- **Journal de livraison** : chaque tentative est enregistrée (statut HTTP, durée), consultable et rejouable depuis l'API admin.

**Cas particulier dès N6 : l'accès en ligne via LearnHub.** Pour une variante `online_access` dont le fournisseur est LearnHub, la livraison consiste à ouvrir l'accès au cours dans LearnHub. En N6, un adaptateur du module entitlement appelle l'API de LearnHub (inscription au cours, puis désinscription en cas de révocation). En N8, ce lien peut passer par un webhook sortant standard (`entitlement.granted`, `entitlement.revoked`) auquel LearnHub s'abonne comme n'importe quelle app. Le contrat côté LearnHub reste à définir (voir section 12).

---

## 9. Erreurs

Toutes les erreurs REST suivent le format **Problem Details** (RFC 9457), type `application/problem+json`, complété par un `code` stable :

```json
{
  "type": "https://docs.commercehub.example/errors/out-of-stock",
  "title": "Stock insuffisant",
  "status": 409,
  "code": "OUT_OF_STOCK",
  "detail": "Il ne reste que 1 unité de la variante demandée.",
  "instance": "/store/v1/carts/cart_01JF8X2K9Q/lines",
  "errors": [ { "field": "quantity", "message": "Maximum disponible : 1" } ]
}
```

| Code | HTTP | Cas | Exception de domaine |
|---|---|---|---|
| `VALIDATION_ERROR` | 422 | Corps ou paramètres invalides | (validation Pydantic) |
| `INVALID_SIGNATURE` | 400 | Webhook entrant dont la signature Stripe est absente ou fausse : rien n'est traité | `InvalidWebhookSignature` |
| `UNAUTHENTICATED` | 401 | Jeton absent ou expiré | |
| `FORBIDDEN` | 403 | Rôle ou permission insuffisants | |
| `NOT_FOUND` | 404 | Ressource inconnue (ou invisible pour l'appelant) | `ProductNotFound`, `VariantNotFound`, `CartNotFound`, `OrderNotFound`, `PaymentNotFound`, `ReservationNotFound` |
| `OUT_OF_STOCK` | 409 | Quantité demandée indisponible | `OutOfStock` |
| `INVALID_TRANSITION` | 409 | Changement de statut interdit par la machine à états | `InvalidTransition` |
| `CART_NOT_ACTIVE` | 409 | Panier déjà validé ou expiré | `CartNotActive` |
| `CART_EMPTY` | 409 | Validation d'un panier sans ligne | `CartEmpty` |
| `PROMOTION_NOT_APPLICABLE` | 409 | Code promo inconnu, expiré ou non cumulable | `PromotionNotApplicable` |
| `REFUND_EXCEEDS_CAPTURED` | 409 | Remboursement supérieur au montant capturé | `RefundExceedsCaptured` |
| `IDEMPOTENCY_KEY_REUSED` | 409 | Même clé, corps différent | `IdempotencyKeyReused` |
| `VARIANT_NOT_SELLABLE` | 409 | Variante non publiée ou absente du canal | `VariantNotSellable` |
| `PRICE_NOT_FOUND` | 409 | Aucun prix défini pour la variante, la devise et le canal | `PriceNotFound` |
| `RESERVATION_EXPIRED` | 409 | Réservation de stock expirée avant validation | `ReservationExpired` |
| `FULFILLMENT_EXCEEDS_ORDERED` | 409 | Expédition supérieure à la quantité commandée | `FulfillmentExceedsOrdered` |
| `RETURN_EXCEEDS_SHIPPED` | 409 | Retour supérieur à la quantité expédiée | `ReturnExceedsShipped` |
| `LICENSE_KEYS_EXHAUSTED` | 409 | Plus aucune clé de licence disponible | `LicenseKeysExhausted` |
| `SLOT_UNAVAILABLE` | 409 | Créneau de prestation complet, passé ou trop proche | `SlotUnavailable` |
| `BOOKING_NOT_CANCELABLE` | 409 | Rendez-vous non annulable (hors délai ou passé) | `BookingNotCancelable` |
| `SUBSCRIPTION_NOT_ACTIVE` | 409 | Action impossible dans le statut de l'abonnement | `SubscriptionNotActive` |
| `DOWNLOAD_LIMIT_REACHED` | 403 | Nombre maximal de téléchargements atteint | `DownloadLimitReached` |
| `ENTITLEMENT_NOT_ACTIVE` | 403 | Accès numérique expiré ou révoqué | `EntitlementNotActive` |
| `WITHDRAWAL_CONSENT_REQUIRED` | 422 | Accord exprès du client manquant pour un accès immédiat (numérique ou prestation) | `WithdrawalConsentRequired` |
| `LEGAL_TEXT_OUTDATED` | 409 | Version de texte juridique qui n'est plus en vigueur | `LegalTextOutdated` |
| `PRECONDITION_FAILED` | 412 | `If-Match` ne correspond plus | `StaleVersion` |
| `RATE_LIMITED` | 429 | Trop de requêtes (en-tête `Retry-After`) | |
| `PAYMENT_PROVIDER_UNAVAILABLE` | 503 | Stripe injoignable | `PaymentProviderUnavailable` |
| `TAX_UNAVAILABLE` | 503 | Stripe Tax injoignable | `TaxCalculationUnavailable` |

Les codes propres aux documents de vente, aux virements et au profil fiscal sont en section 13.6 ; ceux des moyens de paiement en section 14.7.

---

## 10. Versionnement et tests de contrat

### 10.1 Règles d'évolution

- **Changement compatible** (ajout d'un champ optionnel, d'un endpoint, d'un type d'événement) : sans changement de version.
- **Changement incompatible** (suppression ou renommage d'un champ, changement de type ou de sens) :
  - API REST : nouvelle version de chemin (`/store/v2`), l'ancienne reste disponible pendant une période annoncée, avec les en-têtes `Deprecation` et `Sunset`.
  - Événements : nouvelle `version` du type ; le producteur publie les deux versions pendant la transition.
- Les consommateurs ignorent les champs qu'ils ne connaissent pas.

### 10.2 Tests et outils

| Contrat | Test | Outil proposé |
|---|---|---|
| OpenAPI store et admin | Spécification générée et versionnée dans `docs/openapi/`, différences incompatibles bloquées en CI | FastAPI, oasdiff |
| Comportement des API | Tests générés à partir de la spécification (cas limites, codes d'erreur) | Schemathesis |
| Interfaces des modules | Tests unitaires sur les protocoles, frontières vérifiées en CI | pytest, import-linter |
| Événements | Chaque payload publié est validé contre son JSON Schema en test | jsonschema |
| Webhooks Stripe | Rejeu d'événements réels de test, signature comprise | Stripe CLI |

---

## 11. Contrats par niveau

| Niveau | Contrats introduits ou complétés |
|---|---|
| N0 | Conventions de base, `store` minimal (produits, panier, complétion), webhook `payment_intent.succeeded`, événements `order.placed`, `order.paid`, `payment.succeeded` |
| N1 | API `admin` (catalogue, lecture des commandes), catégories, médias, `product.published` |
| N2 | Comptes clients, lignes de panier complètes, adresses, suivi de commande |
| N3 | Machine à états exposée, capture, remboursements, annulation, supervision de l'outbox, webhooks Stripe complets ; `payment.settled` (commissions) |
| N4 | Stock et entrepôts dans l'admin, interface `InventoryService`, événements `stock.*` |
| N5 | Listes de prix, promotions et codes promo, taxes ; preuves de localisation pour la TVA et suivi du seuil de 10 000 € ; factures, avoirs, profil fiscal, virements Stripe, export `sales-facts`, `invoice.issued`, `credit_note.issued`, `payout.*` |
| N6 | Expéditions, retours, livraison numérique (accès, téléchargements, clés, LearnHub), prestations et créneaux, textes juridiques versionnés et accords du client ; événements `fulfillment.*`, `return.received`, `entitlement.*`, `booking.*`, `order.revenue_recognized` |
| N6b | Abonnements : plans, souscription, renouvellement, résiliation ; webhooks Stripe Billing ; événements `subscription.*` |
| N7 | Canaux : contexte de canal dans toutes les API |
| N8 | Apps tierces, jetons et permissions, webhooks sortants, GraphQL éventuel en complément ; références externes (EXTERNAL_REF) pour les connecteurs |
| N9 | Contrats de recherche (modèles de lecture) |

---

## 12. Choix à trancher

- Format des identifiants : UUID v7 ou identifiants préfixés (`prod_`, `ord_`...). Les exemples utilisent la forme préfixée. **Décidé le 19 décembre 2026** : UUID v7 en base, forme préfixée dans l'API, calculée à partir de l'UUID. Le numéro de commande lisible (`CH-000123`) reste à part.
- REST seul, ou REST plus GraphQL en N8 (pour comparer avec Saleor).
- Authentification client : jeton porteur (JWT court + renouvellement) ou session par cookie pour la vitrine.
- Liste exacte des rôles admin et des permissions des apps.
- Durée de conservation des clés d'idempotence et des événements publiés.
- Bus d'événements : outbox lue par le worker seule (proposé), ou ajout d'un broker (Redis Streams, NATS...) en N9.
- Contrat d'intégration avec LearnHub : API appelée par un adaptateur (N6) ou webhook sortant standard (N8), identifiants partagés (e-mail du client ou compte commun).
- Abonnements : Stripe Billing comme source de vérité de la facturation (proposé), avec synchronisation par webhooks.
- Réservation de créneau : blocage temporaire du créneau pendant le checkout (`hold_slot`) et durée de ce blocage.

---

## 13. Préparation comptable

> Section ajoutée en décembre 2026. Elle complète les contrats précédents sans les modifier. Le modèle correspondant est décrit dans modelisation.md, section 11.

CommerceHub n'expose pas d'écritures comptables. Il expose des **faits financiers complets** (factures, avoirs, encaissements, commissions, virements, ventes acquises), que n'importe quel connecteur comptable peut consommer : par les événements, par l'API admin ou par un export.

### 13.1 Événements financiers

| Type | Producteur | Contenu principal | Consommateurs | Niveau |
|---|---|---|---|---|
| `invoice.issued` | order | document_id, numéro, order_id, lignes complètes, `tax_summary`, `buyer_snapshot`, totaux | notification (envoi de la facture), connecteur comptable, volet data | N5 |
| `credit_note.issued` | order | document_id, numéro, facture corrigée, refund_id éventuel, lignes, totaux | notification, connecteur comptable, volet data | N5 |
| `payment.settled` | payment | payment_id ou refund_id, montant brut, commission, net, date de disponibilité | connecteur comptable, volet data | N3 |
| `payout.paid` | payment | payout_id, montant net versé, date d'arrivée, liste des balance transactions | connecteur comptable (rapprochement bancaire), volet data | N5 |
| `payout.failed` | payment | payout_id, motif | notification (back-office) | N5 |
| `order.revenue_recognized` | order | order_id, order_line_id, `recognized_at`, période de service éventuelle, montant HT | connecteur comptable (produits constatés d'avance), volet data | N6 |

### 13.2 Règles des événements financiers

En plus des garanties de la section 6.2 :

- **Payload autosuffisant** : il porte toute la décomposition (HT, remise, base, taux, TVA, TTC, par ligne) et les copies figées (vendeur, acheteur, libellés). Un connecteur n'a jamais besoin d'appeler l'API pour comptabiliser un fait.
- **Jamais de correction par modification** : un fait financier publié n'est jamais republié avec d'autres montants. Une erreur se corrige par un fait inverse (`credit_note.issued`).
- **Montants en centimes** avec leur devise, comme partout ailleurs ; les taux sont des chaînes décimales (`"20.000"`), jamais des flottants.
- **Clé naturelle** : le numéro de document (`FA-2027-000042`) est unique et stable ; un connecteur s'en sert pour dédupliquer, en plus de l'`id` de l'événement.
- **Aucun code comptable** dans les payloads : seulement des natures neutres (`revenue_category`, `regime`, `tax_code`).

Exemple de payload `invoice.issued` (l'enveloppe est celle de la section 6.1) :

```json
{
  "document_id": "doc_01JG2B7K4M",
  "kind": "invoice",
  "number": "FA-2027-000042",
  "order_id": "ord_01JF8Y0A7N",
  "issued_at": "2027-01-15T09:12:44Z",
  "currency": "EUR",
  "buyer_snapshot": {
    "buyer_type": "business",
    "legal_name": "Atelier Exemple SARL",
    "vat_number": "FR00123456789",
    "siren": "123456789",
    "billing_address": { "lines": ["1 rue Exemple"], "postal_code": "75001", "city": "Paris", "country": "FR" }
  },
  "lines": [
    {
      "description": "Formation Python - accès en ligne 12 mois",
      "revenue_category": "digital_service",
      "quantity": 1,
      "unit_amount": 15000,
      "discount_amount": 1500,
      "taxable_amount": 13500,
      "tax": { "rate": "20.000", "country": "FR", "regime": "domestic", "tax_code": "txcd_10000000", "amount": 2700 },
      "total": 16200,
      "service_period": { "start": "2027-01-15", "end": "2028-01-14" }
    },
    {
      "description": "Frais de port",
      "revenue_category": "shipping_fee",
      "quantity": 1,
      "unit_amount": 500,
      "discount_amount": 0,
      "taxable_amount": 500,
      "tax": { "rate": "20.000", "country": "FR", "regime": "domestic", "tax_code": "txcd_92010001", "amount": 100 },
      "total": 600,
      "service_period": null
    }
  ],
  "tax_summary": [
    { "country": "FR", "regime": "domestic", "rate": "20.000", "taxable_amount": 14000, "tax_amount": 2800 }
  ],
  "subtotal": 15500,
  "discount_total": 1500,
  "tax_total": 2800,
  "total": 16800
}
```

Les `tax_code` sont des exemples au format Stripe Tax ; les codes réels sont choisis en N5.

### 13.3 Endpoints

| API | Ressource | Endpoints | Rôle requis | Niveau |
|---|---|---|---|---|
| store | Documents de vente du client | `GET /store/v1/orders/{id}/documents`, `GET /store/v1/documents/{id}/pdf` | client propriétaire | N5 |
| store | Profil fiscal | `GET/PUT /store/v1/customers/me/tax-profile` (type d'acheteur, raison sociale, numéro de TVA, SIREN) | client connecté | N5 |
| admin | Documents de vente | `GET /admin/v1/documents?kind=&from=&to=`, `GET /admin/v1/documents/{id}`, `POST /admin/v1/orders/{id}/invoice` (émission manuelle) | `order_manager` | N5 |
| admin | Avoirs | `POST /admin/v1/documents/{id}/credit-notes` (lignes et montants à créditer, motif) | `order_manager` | N5 |
| admin | Virements Stripe | `GET /admin/v1/payouts`, `GET /admin/v1/payouts/{id}` (avec ses balance transactions) | `admin` | N5 |
| admin | Export des faits de vente | `GET /admin/v1/exports/sales-facts?from=&to=&format=csv` : une ligne par ligne de document, avec nature de revenu, pays, régime, taux, montants, numéro de document, dates | `admin` | N5 |
| admin | Références externes | `GET /admin/v1/external-refs?system=&entity_type=` (état de synchronisation) | `admin` | N8 |

Il n'y a **aucune route de modification** d'un document émis : ni `PATCH`, ni `DELETE`.

L'export `sales-facts` n'est pas un FEC : c'est un export neutre des faits. Le FEC et le choix des comptes relèvent du logiciel comptable ou du connecteur.

### 13.4 Interfaces de modules

```mermaid
classDiagram
    direction LR

    class SalesDocumentService {
        <<interface>>
        +issue_invoice(order_id) SalesDocumentView
        +issue_credit_note(document_id, lines, reason, refund_id) SalesDocumentView
        +get(document_id) SalesDocumentView
        +list_for_order(order_id) list~SalesDocumentView~
    }
    class SettlementService {
        <<interface>>
        +record_balance_transaction(provider_balance_tx) BalanceTransactionView
        +record_payout(provider_payout) PayoutView
        +reconcile_payout(payout_id) PayoutReconciliation
    }
    class CustomerTaxProfileService {
        <<interface>>
        +get(customer_id) Optional~TaxProfileView~
        +upsert(customer_id, profile) TaxProfileView
    }
    class SalesDocumentView {
        <<dto>>
        +DocumentId document_id
        +str kind
        +str number
        +OrderId order_id
        +Money total
        +Money tax_total
        +list~TaxSummaryLine~ tax_summary
        +datetime issued_at
    }
    class PayoutReconciliation {
        <<dto>>
        +PayoutId payout_id
        +Money expected_net
        +Money received
        +bool matched
        +list~str~ missing_refs
    }

    SalesDocumentService ..> SalesDocumentView
    SettlementService ..> PayoutReconciliation
```

`SalesDocumentService` appartient au module order, `SettlementService` au module payment, `CustomerTaxProfileService` au module customer. Extrait Python de l'interface du module order :

```python
from typing import Protocol, Sequence

from commercehub.shared.ids import DocumentId, OrderId, RefundId
from commercehub.order.dto import CreditLine, SalesDocumentView


class SalesDocumentService(Protocol):
    def issue_invoice(self, order_id: OrderId) -> SalesDocumentView:
        """Émet la facture d'une commande payée.

        Réserve le prochain numéro de la série en verrouillant DOCUMENT_SEQUENCE,
        copie les identités du vendeur et de l'acheteur, puis publie
        invoice.issued dans la même transaction. Idempotent : un second appel
        renvoie la facture déjà émise.
        """
        ...

    def issue_credit_note(
        self,
        document_id: DocumentId,
        lines: Sequence[CreditLine],
        reason: str,
        refund_id: RefundId | None = None,
    ) -> SalesDocumentView:
        """Émet un avoir sur une facture, sans jamais la modifier.

        Lève CreditNoteExceedsInvoice si le cumul des avoirs dépasse la facture.
        """
        ...
```

### 13.5 Webhooks Stripe complémentaires

| Événement ou appel Stripe | Effet dans CommerceHub | Niveau |
|---|---|---|
| Après `payment_intent.succeeded` et `charge.refunded` : lecture de la balance transaction du paiement ou du remboursement | BALANCE_TRANSACTION (brut, commission, net), publication de `payment.settled` | N3 |
| `payout.paid` | PAYOUT `paid`, lecture des balance transactions du virement, rapprochement, publication de `payout.paid` | N5 |
| `payout.failed` | PAYOUT `failed`, publication de `payout.failed` | N5 |

Comme en section 7.2, les noms exacts et le moment où la commission est disponible sont à vérifier dans la documentation de la version d'API Stripe utilisée.

### 13.6 Erreurs ajoutées

| Code | HTTP | Cas | Exception de domaine |
|---|---|---|---|
| `DOCUMENT_ALREADY_ISSUED` | 409 | Facture déjà émise pour cette commande | `DocumentAlreadyIssued` |
| `ORDER_NOT_INVOICEABLE` | 409 | Commande non payée ou annulée | `OrderNotInvoiceable` |
| `CREDIT_NOTE_EXCEEDS_INVOICE` | 422 | Cumul des avoirs supérieur à la facture | `CreditNoteExceedsInvoice` |
| `INVALID_VAT_NUMBER` | 422 | Numéro de TVA intracommunautaire au format invalide ou refusé par le contrôle VIES | `InvalidVatNumber` |
| `PAYOUT_NOT_RECONCILED` | 409 | Montant versé différent de la somme des balance transactions | `PayoutNotReconciled` |

### 13.7 Choix à trancher

- Émission automatique de la facture à `order.paid`, ou à l'expédition pour les produits physiques (N5, à valider avec l'expert-comptable).
- Connecteur comptable : processus séparé qui lit les événements par webhook sortant (N8, proposé), ou consommateur interne de l'outbox.
- Contrôle VIES du numéro de TVA : synchrone à la saisie, ou asynchrone avec un statut « à vérifier » (N5).
- Export `sales-facts` : CSV seul, ou aussi JSON Lines pour le volet data.

---

## 14. Moyens de paiement

Décision du 19 décembre 2026 (modelisation.md, section 12). Tous les moyens passent par Stripe ; ce qui suit complète les sections 3, 6, 7 et 9.

### 14.1 Moyens disponibles pour un panier

`GET /store/v1/carts/{cart_id}` renvoie en plus la liste des moyens que CommerceHub autorise pour ce panier, avec la raison quand le virement est exclu :

```json
{
  "payment_methods": [
    { "method": "card", "wallets": ["apple_pay", "google_pay"] },
    { "method": "paypal" },
    { "method": "bank_transfer", "available": false, "reason": "SLOT_TOO_SOON", "earliest_slot_for_transfer": "2027-01-04T09:00:00Z" }
  ]
}
```

| Raison | Sens |
|---|---|
| `NO_SERVICE_LINE` | Le panier ne contient pas de prestation |
| `SLOT_TOO_SOON` | Le créneau le plus proche commence moins de 5 jours après aujourd'hui |
| `SUBSCRIPTION_IN_CART` | Le panier contient une ligne en abonnement |

`POST .../complete` crée l'intention de paiement avec ces seuls moyens (`card`, `paypal`, `customer_balance` chez Stripe). Le Payment Element affiche les portefeuilles quand l'appareil les accepte.

### 14.2 Suivi d'une commande payée par virement

`GET /store/v1/orders/{order_id}` renvoie le paiement en attente et ses instructions, pour l'écran de confirmation et le lien de l'e-mail :

```json
{
  "status": "pending_payment",
  "payment": {
    "method": "bank_transfer",
    "status": "awaiting_transfer",
    "amount": { "amount": 25900, "currency": "EUR" },
    "amount_received": { "amount": 0, "currency": "EUR" },
    "expires_at": "2026-12-23T23:59:59+01:00",
    "transfer_instructions": {
      "iban": "FR76 ...",
      "bic": "...",
      "account_holder": "WebTech Solutions",
      "reference": "CH-000125"
    }
  }
}
```

### 14.3 Endpoints ajoutés

| Méthode | Chemin | Rôle | Niveau |
|---|---|---|---|
| GET | `/admin/v1/payments?method=bank_transfer&status=awaiting_transfer` | Virements attendus, avec montant reçu et date limite | N6 |
| POST | `/admin/v1/payments/{payment_id}/excess` | Traiter un excédent : `{ "action": "refund" }` ou `{ "action": "keep_as_credit" }` | N6 |
| POST | `/admin/v1/payments/{payment_id}/extend` | Repousser la date limite d'un virement (et la retenue du créneau), si le créneau le permet | N6 |

### 14.4 Webhooks Stripe ajoutés

| Événement Stripe | Effet dans CommerceHub | Niveau |
|---|---|---|
| `payment_intent.succeeded` (déjà géré) | Renseigne aussi `method` et `wallet` | N3 |
| `payment_intent.requires_action` | Virement choisi : paiement `awaiting_transfer`, instructions enregistrées, `payment.awaiting_transfer` | N6 |
| `payment_intent.partially_funded` | Virement partiel : `amount_received` mis à jour, `payment.partially_funded` | N6 |
| `cash_balance.funds_available` | Fonds reçus sans paiement ouvert (excédent, virement après expiration) : alerte dans le back-office | N6 |

Comme en section 7.2, les noms et le contenu exacts sont à vérifier dans la documentation de la version d'API Stripe utilisée.

### 14.5 Événements de domaine ajoutés

| Type | Producteur | Contenu principal | Consommateurs | Niveau |
|---|---|---|---|---|
| `payment.awaiting_transfer` | payment | payment_id, order_id, montant, instructions, expires_at | notification (e-mail avec IBAN et référence) | N6 |
| `payment.partially_funded` | payment | payment_id, montant reçu, reste à payer | notification (demande de complément) | N6 |
| `payment.transfer_expired` | payment | payment_id, order_id | order (annulation), booking (libération), notification | N6 |
| `booking.slot_held` | booking | hold_id, slot_id, order_id, expires_at | volet data | N6 |
| `booking.hold_released` | booking | hold_id, motif (expiration, annulation) | volet data | N6 |

### 14.6 Interfaces de modules

```python
# payment/public.py (extrait)
class PaymentService(Protocol):
    def available_methods(self, cart: CartSummaryDTO) -> list[PaymentMethodOptionDTO]: ...
    def expire_overdue_transfers(self, now: datetime) -> int: ...

# booking/public.py (extrait)
class BookingService(Protocol):
    def hold_slot(self, slot_id: UUID, order_line_id: UUID, expires_at: datetime) -> SlotHoldDTO: ...
    def release_hold(self, hold_id: UUID, reason: Literal["expired", "canceled"]) -> None: ...
    def convert_hold(self, hold_id: UUID) -> BookingDTO: ...
```

### 14.7 Erreurs ajoutées

| Code | HTTP | Cas | Exception de domaine |
|---|---|---|---|
| `PAYMENT_METHOD_NOT_AVAILABLE` | 409 | Moyen de paiement non autorisé pour ce panier (par exemple un virement pour un créneau trop proche) | `PaymentMethodNotAvailable` |
| `SLOT_HOLD_EXPIRED` | 409 | Retenue de créneau expirée avant le paiement | `SlotHoldExpired` |

### 14.8 Choix à trancher

- **Rappel avant la date limite** : un seul e-mail la veille (proposé), ou un e-mail chaque jour ouvré. **Décidé le 19 décembre 2026** : un seul e-mail, la veille.
- **Référence du virement** : numéro de commande (proposé, lisible) ou référence générée par Stripe.
