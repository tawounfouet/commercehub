# CommerceHub - Modélisation du domaine

> Les entités de CommerceHub, leurs champs, leurs relations et leurs règles.
> Document vivant, construit avec la méthode WebTech Forge : il évolue à chaque ADR qui touche au modèle.
> Documents liés : feuille-de-route.md (quoi construire et dans quel ordre) et architecture.md (comment le système est construit).

---

## Comment lire ce document

Le modèle est présenté à trois niveaux de détail, du plus simple au plus complet, comme sur la page « Modélisation » du Whiteboard :

1. **La vue par module** : les entités principales de chaque module et leurs liens, pour comprendre le domaine en un coup d'œil.
2. **L'ERD simplifié** : les 14 entités centrales avec leurs clés et leurs cardinalités.
3. **L'ERD complet** : les 41 tables avec tous leurs champs typés. C'est la référence pour écrire les migrations.

La section 5 explique comment le modèle couvre les trois types de produits (physiques, numériques, services) et les abonnements. Viennent ensuite le dictionnaire des entités, les cycles de vie, les contraintes et les choix encore ouverts. La section 11 propose les tables et les colonnes qui prépareront une liaison avec un logiciel comptable ; elles ne sont pas comptées dans les 41 tables. La section 12 ajoute ce que demandent les moyens de paiement retenus (carte, Apple Pay, Google Pay, PayPal, virement pour les prestations) : des colonnes sur PAYMENT et CUSTOMER, et la table SLOT_HOLD. La section 13 décrit deux tables techniques arrivées avec le paiement de N0, pour l'idempotence de la validation du panier et le journal des webhooks Stripe ; elles ne sont pas non plus comptées dans les 41 tables.

**Règle de vérité** : en cas d'écart entre ce document et le Whiteboard, **c'est ce document qui fait foi**, et le Whiteboard est mis à jour. Tout ADR qui modifie le modèle met ce document à jour dans le même commit.

## Sommaire

1. [Conventions](#1-conventions)
2. [Vue par module](#2-vue-par-module)
3. [ERD simplifié](#3-erd-simplifié)
4. [ERD complet](#4-erd-complet)
5. [Types de produits, livraison et abonnements](#5-types-de-produits-livraison-et-abonnements)
6. [Dictionnaire des entités](#6-dictionnaire-des-entités)
7. [Cycles de vie](#7-cycles-de-vie)
8. [Contraintes et invariants](#8-contraintes-et-invariants)
9. [Choix à trancher](#9-choix-à-trancher)
10. [Faire évoluer le modèle](#10-faire-évoluer-le-modèle)
11. [Préparation comptable](#11-préparation-comptable)
12. [Moyens de paiement](#12-moyens-de-paiement)
13. [Tables techniques de N0](#13-tables-techniques-de-n0)

---

## 1. Conventions

- **Identifiants** : `uuid` v7, générés par `uuidv7()` (PostgreSQL 18) ou `uuid.uuid7()` (Python 3.14) ; l'API les expose avec un préfixe de type. Décidé le 19 décembre 2026, ADR 0003 en N0.
- **Montants** : `bigint` en unités mineures (centimes) + `currency` (code ISO 4217). Jamais de flottant.
- **Dates** : `timestamptz`, en UTC.
- **Dans un module** : vraie clé étrangère (FK), trait plein dans le diagramme.
- **Entre deux modules** : simple référence par identifiant, **sans clé étrangère** (règle de dépendance, voir architecture.md, section 8), trait pointillé dans le diagramme. Le champ porte le commentaire « réf. <module> ».
- Les entités de N6 à N8 (Fulfillment, Return, livraison numérique, rendez-vous, abonnements en N6b, Channel...) sont présentes pour donner la cible, mais ne sont construites qu'à leur niveau.

---

## 2. Vue par module

Les entités sont regroupées par module, comme dans le code (voir architecture.md, section 7). Ici les noms suivent le code (PascalCase) ; les tables correspondantes sont en majuscules dans les ERD.

### 2.1 Schéma ASCII

```
+------------------------+  +---------------------------------+  +-------------------------+
| pricing + promotion    |  | catalog                         |  | inventory               |
|                        |  |                                 |  |                         |
|  PriceList             |  |  Category                       |  |  Warehouse              |
|    ^                   |  |    ^  (n:n)                     |  |    ^                    |
|  Price                 |  |  Product <--- ProductOption     |  |  StockLevel             |
|                        |  |    ^                            |  |    ^                    |
|  Promotion             |  |  ProductVariant                 |  |  Reservation            |
|    ^                   |  |                                 |  |                         |
|  PromotionRule         |  |                                 |  |                         |
|                        |  |                                 |  |                         |
+------------------------+  +---------------------------------+  +-------------------------+

+------------------------+  +---------------------------------+  +-------------------------+
| customer + cart        |  | order                           |  | payment + fulfillment   |
|                        |  |                                 |  |                         |
|  Customer              |  |  Order                          |  |  Payment                |
|    ^       ^           |  |    ^                            |  |    ^                    |
|  Address   Cart        |  |  OrderLine                      |  |  Refund                 |
|            ^           |  |    ^                            |  |                         |
|            CartLine    |  |  Adjustment                     |  |  Fulfillment            |
|                        |  |                                 |  |    ^                    |
|                        |  |                                 |  |  Return                 |
|                        |  |                                 |  |                         |
+------------------------+  +---------------------------------+  +-------------------------+


+------------------------+  +---------------------------------+  +-------------------------+
| entitlement (N6)       |  | booking (N6)                    |  | subscription (N6b)      |
|                        |  |                                 |  |                         |
|  DigitalAsset          |  |  ServiceOffering                |  |  SellingPlan            |
|    ^                   |  |    ^         ^                  |  |    ^                    |
|  Entitlement           |  |  Slot  <--- ServiceBooking      |  |  Subscription           |
|    ^                   |  |                                 |  |    ^                    |
|  LicenseKey            |  |                                 |  |  SubscriptionCycle      |
|                        |  |                                 |  |                         |
+------------------------+  +---------------------------------+  +-------------------------+

  Slot = AvailabilitySlot.
  Flèche (---> ou ^) : dans un module, l'entité d'où part la flèche porte une clé étrangère
  vers celle qu'elle vise (plusieurs pour une).

  Références entre modules (par identifiant, sans clé étrangère) :
    Price, StockLevel, CartLine, OrderLine  ==>  ProductVariant
    Reservation                             ==>  Cart ou Order
    Order                                   ==>  Cart (1:1), Customer
    Adjustment                              ==>  Promotion
    Payment, Fulfillment                    ==>  Order
    DigitalAsset, LicenseKey, ServiceOffering,
    SellingPlan                             ==>  ProductVariant
    Entitlement, ServiceBooking             ==>  OrderLine, Customer
    Subscription                            ==>  Customer ; SubscriptionCycle ==> Order

  Le module tax n'a pas de table : il calcule la TVA via Stripe Tax, et le résultat
  est figé sur Product (code fiscal), Order (pays, preuves, total) et Adjustment.
```

Le tableau ci-dessous détaille les champs clés et les relations de chaque entité.

### 2.2 Entités et relations par module

| Module | Entité | Champs clés | Relations |
|---|---|---|---|
| pricing + promotion | Promotion | code, type, valeur, limite d'usage | |
| | PromotionRule | condition, cible | n:1 vers Promotion |
| | PriceList | type, période, groupe de clients | |
| | Price | montant, devise | n:1 vers PriceList ; réf. vers ProductVariant |
| catalog | Category | nom, slug, parent (arbre) | |
| | Product | titre, statut, médias, type de produit, code fiscal | n:n avec Category |
| | ProductOption | ex. taille, couleur | n:1 vers Product |
| | ProductVariant | SKU, valeurs d'options, mode de livraison | n:1 vers Product |
| inventory | Warehouse | nom, adresse | |
| | StockLevel | physique, réservé, disponible | n:1 vers Warehouse ; réf. vers ProductVariant |
| | Reservation | quantité, expiration | n:1 vers StockLevel ; réf. vers Cart ou Order |
| customer + cart | Customer | e-mail, compte (invité possible) | |
| | Address | adresse postale | n:1 vers Customer |
| | Cart | statut, devise, e-mail, commande créée à la validation | n:1 vers Customer ; réf. vers Order |
| | CartLine | quantité, prix figé, titre copié, ordre d'ajout | n:1 vers Cart ; réf. vers ProductVariant |
| order | Order | statut (machine à états), totaux dont la TVA, pays retenu pour la TVA et ses preuves, e-mail copié du panier | réf. vers Cart (1:1) et Customer |
| | OrderLine | quantité, prix unitaire, copie du produit et du mode de livraison | n:1 vers Order ; réf. vers ProductVariant |
| | Adjustment | remise ou taxe (montant figé par ligne) | n:1 vers OrderLine ; réf. vers Promotion |
| | OrderConsent | type d'accord, version du texte, date, confirmation envoyée | n:1 vers Order ; réf. vers LegalText (shared) |
| payment + fulfillment | Payment | statut, montant, PaymentIntent Stripe | réf. vers Order |
| | Refund | montant, motif | n:1 vers Payment |
| | Fulfillment | colis, suivi, lignes expédiées | réf. vers Order |
| | Return | lignes, motif | n:1 vers Fulfillment |
| entitlement (N6) | DigitalAsset | fichier privé ou accès en ligne, limites | réf. vers ProductVariant |
| | LicenseKey | clé chiffrée, statut | n:1 vers Entitlement (une fois attribuée) ; réf. vers ProductVariant |
| | Entitlement | type d'accès, statut, téléchargements, expiration | n:1 vers DigitalAsset ; réf. vers OrderLine, Customer, Subscription |
| booking (N6) | ServiceOffering | durée, lieu, délai, rendez-vous obligatoire | réf. vers ProductVariant (1:1) |
| | AvailabilitySlot | début, fin, capacité, places prises | n:1 vers ServiceOffering |
| | ServiceBooking | statut, date, notes | n:1 vers ServiceOffering et AvailabilitySlot ; réf. vers OrderLine, Customer |
| subscription (N6b) | SellingPlan | fréquence, essai, prix récurrent | réf. vers ProductVariant |
| | Subscription | statut, période en cours, résiliation | n:1 vers SellingPlan ; réf. vers Customer |
| | SubscriptionCycle | période, facture Stripe, statut | n:1 vers Subscription ; réf. vers Order (commande de renouvellement) |

---

## 3. ERD simplifié

Les 14 entités centrales, avec leurs clés et leurs cardinalités. Chaque entité a aussi un `id` en clé primaire.

### 3.1 Schéma ASCII

```
  CATEGORY ----- n:n ----- PRODUCT                 WAREHOUSE
                              |                        |
                             1:n                      1:n
                              v                        v
  PRICE <====== 1:n ===== PRODUCT_VARIANT ===== 1:n ==> STOCK_LEVEL
                           |         |
                  +== 1:n =+         += 1:n ==+
                  v                           v
              CART_LINE                   ORDER_LINE ----- 1:n --> ADJUSTMENT
                  ^                           ^
                 1:n                         1:n
                  |                           |
                CART ========= 1:1 ======== ORDER ===== 1:n ==> PAYMENT
                  ^                           |
                 1:n                         1:n
                  |                           v
              CUSTOMER                   FULFILLMENT

  ---  clé étrangère dans un module          ===  référence entre modules (sans FK)
  Les flèches vont du côté 1 vers le côté n.
  Types de produits : PRODUCT.type et PRODUCT_VARIANT.delivery_method,
  copié sur ORDER_LINE (voir la section 5).
  TVA : PRODUCT.tax_code, ORDER.tax_country et tax_total, ADJUSTMENT de type tax.
```

### 3.2 Schéma Mermaid

```mermaid
erDiagram
    CATEGORY }o--o{ PRODUCT : "classe"
    PRODUCT ||--|{ PRODUCT_VARIANT : "se décline en"
    WAREHOUSE ||--o{ STOCK_LEVEL : "stocke"
    CUSTOMER |o--o{ CART : "remplit"
    CART ||--o{ CART_LINE : "contient"
    ORDER ||--|{ ORDER_LINE : "contient"
    ORDER_LINE ||--o{ ADJUSTMENT : "remises et taxes"

    PRODUCT_VARIANT ||..o{ PRICE : "réf."
    PRODUCT_VARIANT ||..o{ STOCK_LEVEL : "réf."
    PRODUCT_VARIANT ||..o{ CART_LINE : "réf."
    PRODUCT_VARIANT ||..o{ ORDER_LINE : "réf."
    CART |o..o| ORDER : "devient"
    ORDER ||..o{ PAYMENT : "réglée par"
    ORDER ||..o{ FULFILLMENT : "expédiée par"

    CATEGORY {
        uuid id PK
        uuid parent_id FK
        string slug UK
    }
    PRODUCT {
        uuid id PK
        string slug UK
        string status
        string type "physical, digital, service"
        string tax_code "code fiscal Stripe Tax"
    }
    WAREHOUSE {
        uuid id PK
        string name
    }
    PRICE {
        uuid id PK
        uuid variant_id "réf. catalog"
        bigint amount
        string currency
    }
    PRODUCT_VARIANT {
        uuid id PK
        uuid product_id FK
        string sku UK
        string delivery_method "shipment, download, license_key, online_access, service"
    }
    STOCK_LEVEL {
        uuid id PK
        uuid warehouse_id FK
        uuid variant_id "réf. catalog"
    }
    CART_LINE {
        uuid id PK
        uuid cart_id FK
        uuid variant_id "réf. catalog"
    }
    ORDER_LINE {
        uuid id PK
        uuid order_id FK
        uuid variant_id "réf. catalog"
        string delivery_method "copie au moment de l'achat"
    }
    CART {
        uuid id PK
        uuid customer_id FK
        string status
    }
    ORDER {
        uuid id PK
        uuid cart_id UK "réf. cart"
        string number UK
        string tax_country "pays retenu pour la TVA"
        bigint tax_total
    }
    ADJUSTMENT {
        uuid id PK
        uuid order_line_id FK
        string kind "discount, tax"
        bigint amount
    }
    PAYMENT {
        uuid id PK
        uuid order_id "réf. order"
        string provider_ref UK
    }
    CUSTOMER {
        uuid id PK
        string email UK
    }
    FULFILLMENT {
        uuid id PK
        uuid order_id "réf. order"
        string tracking_number
    }
```

Dans l'ERD complet, la relation n:n entre CATEGORY et PRODUCT passe par la table de jointure PRODUCT_CATEGORY.

La TVA apparaît par `PRODUCT.tax_code`, `ORDER.tax_country`, `ORDER.tax_total` et les ADJUSTMENT de type `tax` : le module tax n'a pas de table, il calcule via Stripe Tax et le résultat est figé sur la commande.

`PRODUCT.type` et `PRODUCT_VARIANT.delivery_method` figurent ici parce que toute la livraison en dépend : le mode de livraison est copié sur ORDER_LINE au moment de l'achat, et chaque module de livraison ne traite que les lignes de son mode (section 5).

---

## 4. ERD complet

Les 41 tables avec tous leurs champs. C'est ce diagramme qui sert de référence pour écrire les migrations Alembic. Sur le Whiteboard, la section « ERD complet » en affiche le rendu, avec zoom.

### 4.1 Tables du domaine

```mermaid
erDiagram
    %% ---------- catalog ----------
    CATEGORY ||--o{ CATEGORY : "parent de"
    CATEGORY ||--o{ PRODUCT_CATEGORY : "regroupe"
    PRODUCT ||--o{ PRODUCT_CATEGORY : "classé dans"
    PRODUCT ||--o{ PRODUCT_OPTION : "définit"
    PRODUCT_OPTION ||--o{ PRODUCT_OPTION_VALUE : "propose"
    PRODUCT ||--|{ PRODUCT_VARIANT : "se décline en"
    PRODUCT_VARIANT ||--o{ VARIANT_OPTION_VALUE : "combine"
    PRODUCT_OPTION_VALUE ||--o{ VARIANT_OPTION_VALUE : "utilisée par"
    PRODUCT ||--o{ PRODUCT_MEDIA : "illustré par"

    %% ---------- pricing + promotion ----------
    PRICE_LIST ||--o{ PRICE : "contient"
    PROMOTION ||--o{ PROMOTION_RULE : "s'applique selon"

    %% ---------- inventory ----------
    WAREHOUSE ||--o{ STOCK_LEVEL : "stocke"
    STOCK_LEVEL ||--o{ RESERVATION : "réservé par"

    %% ---------- customer + cart ----------
    CUSTOMER ||--o{ ADDRESS : "possède"
    CUSTOMER |o--o{ CART : "remplit"
    CART ||--o{ CART_LINE : "contient"

    %% ---------- order ----------
    ORDER ||--|{ ORDER_LINE : "contient"
    ORDER_LINE ||--o{ ADJUSTMENT : "ajustée par"
    ORDER ||--o{ ORDER_EVENT : "historique"
    ORDER ||--o{ ORDER_CONSENT : "recueille"

    %% ---------- payment + fulfillment ----------
    PAYMENT ||--o{ REFUND : "remboursé par"
    FULFILLMENT ||--|{ FULFILLMENT_LINE : "contient"
    FULFILLMENT ||--o{ RETURN : "retournée par"
    RETURN ||--|{ RETURN_LINE : "contient"
    FULFILLMENT_LINE ||--o{ RETURN_LINE : "retournée par"

    %% ---------- références entre modules (sans FK) ----------
    PRODUCT_VARIANT ||..o{ PRICE : "réf."
    PRODUCT_VARIANT ||..o{ STOCK_LEVEL : "réf."
    PRODUCT_VARIANT ||..o{ CART_LINE : "réf."
    PRODUCT_VARIANT ||..o{ ORDER_LINE : "réf."
    CART |o..o| ORDER : "devient"
    CUSTOMER |o..o{ ORDER : "passe"
    ORDER ||..o{ PAYMENT : "réglée par"
    ORDER ||..o{ FULFILLMENT : "expédiée par"
    ORDER_LINE ||..o{ FULFILLMENT_LINE : "réf."
    PROMOTION |o..o{ ADJUSTMENT : "réf."

    %% ---------- entitlement ----------
    DIGITAL_ASSET ||--o{ ENTITLEMENT : "donne accès via"
    ENTITLEMENT ||--o| LICENSE_KEY : "attribue"

    %% ---------- booking ----------
    SERVICE_OFFERING ||--o{ AVAILABILITY_SLOT : "propose"
    AVAILABILITY_SLOT |o--o{ SERVICE_BOOKING : "réservé par"
    SERVICE_OFFERING ||--o{ SERVICE_BOOKING : "concerne"

    %% ---------- subscription ----------
    SELLING_PLAN ||--o{ SUBSCRIPTION : "souscrit en"
    SUBSCRIPTION ||--o{ SUBSCRIPTION_CYCLE : "facturé par"

    %% ---------- références entre modules (types de produits, abonnements) ----------
    PRODUCT_VARIANT ||..o{ DIGITAL_ASSET : "réf."
    PRODUCT_VARIANT ||..o{ LICENSE_KEY : "réf."
    PRODUCT_VARIANT ||..o| SERVICE_OFFERING : "réf."
    PRODUCT_VARIANT ||..o{ SELLING_PLAN : "réf."
    SELLING_PLAN |o..o{ CART_LINE : "réf."
    ORDER_LINE ||..o{ ENTITLEMENT : "livre"
    ORDER_LINE ||..o| SERVICE_BOOKING : "livre"
    CUSTOMER ||..o{ ENTITLEMENT : "détient"
    CUSTOMER ||..o{ SERVICE_BOOKING : "réserve"
    CUSTOMER ||..o{ SUBSCRIPTION : "souscrit"
    SUBSCRIPTION_CYCLE |o..o| ORDER : "crée"
    SUBSCRIPTION |o..o{ ENTITLEMENT : "prolonge"

    CATEGORY {
        uuid id PK
        uuid parent_id FK "nullable, arbre"
        string name
        string slug UK
    }
    PRODUCT {
        uuid id PK
        string title
        string slug UK
        string status "draft, published, archived"
        string type "physical, digital, service"
        string tax_code "code fiscal Stripe Tax"
        jsonb attributes "attributs dynamiques (ADR N1)"
        timestamptz created_at
    }
    PRODUCT_CATEGORY {
        uuid product_id PK, FK
        uuid category_id PK, FK
    }
    PRODUCT_OPTION {
        uuid id PK
        uuid product_id FK
        string name "ex. taille"
    }
    PRODUCT_OPTION_VALUE {
        uuid id PK
        uuid option_id FK
        string value "ex. M"
    }
    PRODUCT_VARIANT {
        uuid id PK
        uuid product_id FK
        string sku UK
        string title
        string delivery_method "shipment, download, license_key, online_access, service"
        int weight_grams "nullable, physique seulement"
    }
    VARIANT_OPTION_VALUE {
        uuid variant_id PK, FK
        uuid option_value_id PK, FK
    }
    PRODUCT_MEDIA {
        uuid id PK
        uuid product_id FK
        string url "objet R2"
        int position
    }
    PRICE_LIST {
        uuid id PK
        string name
        string type "base, promo, groupe client"
        timestamptz starts_at
        timestamptz ends_at
    }
    PRICE {
        uuid id PK
        uuid price_list_id FK
        uuid variant_id "réf. catalog"
        bigint amount "centimes"
        string currency "ISO 4217"
        int min_quantity
    }
    PROMOTION {
        uuid id PK
        string code UK "nullable"
        string type "pourcentage, montant, livraison"
        bigint value
        int usage_limit
        int usage_count
        boolean combinable
    }
    PROMOTION_RULE {
        uuid id PK
        uuid promotion_id FK
        string kind "condition ou cible"
        jsonb definition
    }
    WAREHOUSE {
        uuid id PK
        string name
        jsonb address
    }
    STOCK_LEVEL {
        uuid id PK
        uuid warehouse_id FK
        uuid variant_id "réf. catalog"
        int on_hand
        int reserved
        int version "verrou optimiste"
    }
    RESERVATION {
        uuid id PK
        uuid stock_level_id FK
        uuid cart_id "réf. cart, nullable"
        uuid order_id "réf. order, nullable"
        int quantity
        timestamptz expires_at
    }
    CUSTOMER {
        uuid id PK
        string email UK
        boolean has_account
        timestamptz created_at
    }
    ADDRESS {
        uuid id PK
        uuid customer_id FK
        string kind "livraison, facturation"
        jsonb lines
        string country "ISO 3166"
    }
    CART {
        uuid id PK
        uuid customer_id FK "nullable (invité)"
        string status "active, completed, abandoned"
        string currency
        timestamptz expires_at
        uuid order_id "réf. order, nullable : commande créée à la validation"
        string email "nullable : destinataire de la confirmation, exigé à la validation"
    }
    CART_LINE {
        uuid id PK
        uuid cart_id FK
        uuid variant_id "réf. catalog"
        uuid selling_plan_id "réf. subscription, nullable"
        string product_title "copie à l'ajout, affichée dans le panier"
        int position "ordre d'ajout"
        int quantity
        bigint unit_amount "prix figé"
    }
    ORDER {
        uuid id PK
        string number UK "lisible, ex. CH-000123"
        string kind "purchase, renewal"
        string tax_country "pays retenu pour la TVA, ISO 3166"
        jsonb tax_evidence "pays de facturation, de la carte, de l'adresse IP"
        uuid customer_id "réf. customer, nullable"
        uuid cart_id "réf. cart, UK"
        string status "machine à états (N3)"
        string currency
        bigint subtotal
        bigint discount_total
        bigint tax_total
        bigint shipping_total
        bigint total
        timestamptz placed_at
        string email "copie de l'e-mail du panier, destinataire de la confirmation"
    }
    ORDER_LINE {
        uuid id PK
        uuid order_id FK
        uuid variant_id "réf. catalog"
        string product_title "copie au moment de l'achat"
        string sku "copie"
        string delivery_method "copie au moment de l'achat"
        uuid selling_plan_id "réf. subscription, nullable"
        int position "ordre des lignes, celui du panier"
        int quantity
        bigint unit_amount
    }
    ADJUSTMENT {
        uuid id PK
        uuid order_line_id FK
        string kind "discount, tax"
        uuid promotion_id "réf. promotion, nullable"
        bigint amount
        string description
    }
    ORDER_EVENT {
        uuid id PK
        uuid order_id FK
        string type
        jsonb payload
        timestamptz occurred_at
    }
    PAYMENT {
        uuid id PK
        uuid order_id "réf. order"
        string provider "stripe"
        string provider_ref UK "PaymentIntent"
        string status "authorized, captured, failed..."
        bigint amount
        bigint captured_amount
        string currency
    }
    REFUND {
        uuid id PK
        uuid payment_id FK
        bigint amount
        string reason
        string provider_ref UK
    }
    FULFILLMENT {
        uuid id PK
        uuid order_id "réf. order"
        uuid warehouse_id "réf. inventory"
        string status
        string tracking_number
        timestamptz shipped_at
    }
    FULFILLMENT_LINE {
        uuid id PK
        uuid fulfillment_id FK
        uuid order_line_id "réf. order"
        int quantity
    }
    RETURN {
        uuid id PK
        uuid fulfillment_id FK
        string status "requested, received, refunded"
        string reason
    }
    RETURN_LINE {
        uuid id PK
        uuid return_id FK
        uuid fulfillment_line_id FK
        int quantity
    }
    DIGITAL_ASSET {
        uuid id PK
        uuid variant_id "réf. catalog"
        string kind "file, online_access"
        string storage_key "objet R2 privé, nullable"
        string provider "ex. learnhub, nullable"
        string external_ref "ex. identifiant du cours, nullable"
        int download_limit "nullable"
        int access_days "nullable = sans limite"
    }
    LICENSE_KEY {
        uuid id PK
        uuid variant_id "réf. catalog"
        string key_ciphertext "clé chiffrée"
        string status "available, assigned, revoked"
        uuid entitlement_id FK "nullable"
        timestamptz assigned_at
    }
    ENTITLEMENT {
        uuid id PK
        uuid customer_id "réf. customer"
        uuid order_line_id "réf. order"
        uuid subscription_id "réf. subscription, nullable"
        uuid asset_id FK "nullable"
        string kind "download, license_key, online_access"
        string status "pending, active, expired, revoked"
        int downloads_count
        timestamptz available_at "fin du délai de rétractation si le client n'a pas renoncé"
        timestamptz expires_at "nullable"
    }
    SERVICE_OFFERING {
        uuid id PK
        uuid variant_id UK "réf. catalog"
        int duration_minutes
        string location_mode "remote, on_site, at_customer"
        int lead_time_hours "délai minimal de réservation"
        boolean requires_slot "rendez-vous obligatoire"
    }
    AVAILABILITY_SLOT {
        uuid id PK
        uuid offering_id FK
        timestamptz starts_at
        timestamptz ends_at
        int capacity
        int booked
    }
    SERVICE_BOOKING {
        uuid id PK
        uuid offering_id FK
        uuid slot_id FK "nullable"
        uuid order_line_id "réf. order"
        uuid customer_id "réf. customer"
        string status "requested, confirmed, completed, canceled, no_show"
        timestamptz starts_at "nullable"
        string notes
    }
    SELLING_PLAN {
        uuid id PK
        uuid variant_id "réf. catalog"
        string interval "week, month, year"
        int interval_count
        int trial_days
        bigint amount "centimes, par période"
        string currency
        string provider_price_ref "Stripe Price"
    }
    SUBSCRIPTION {
        uuid id PK
        uuid customer_id "réf. customer"
        uuid selling_plan_id FK
        string status "trialing, active, past_due, paused, canceled"
        timestamptz current_period_start
        timestamptz current_period_end
        boolean cancel_at_period_end
        string provider_ref UK "Stripe Subscription"
    }
    SUBSCRIPTION_CYCLE {
        uuid id PK
        uuid subscription_id FK
        timestamptz period_start
        timestamptz period_end
        string invoice_ref UK "Stripe Invoice"
        uuid order_id "réf. order, nullable"
        string status "pending, paid, failed"
    }
    ORDER_CONSENT {
        uuid id PK
        uuid order_id FK
        string kind "withdrawal_waiver_digital, withdrawal_waiver_service, subscription_terms, terms_of_sale"
        uuid legal_text_id "réf. shared"
        string text_version "version affichée au client"
        timestamptz accepted_at
        timestamptz confirmation_sent_at "e-mail de confirmation, support durable"
    }
```

### 4.2 Tables techniques partagées : l'outbox et les textes juridiques

Hors domaine, chaque module écrit ses événements dans la table d'outbox, dans la même transaction que ses données (voir architecture.md, section 3.2). Les textes juridiques affichés au client (renonciation au droit de rétractation, conditions d'abonnement, CGV) sont stockés et versionnés dans LEGAL_TEXT, pour pouvoir prouver quelle version le client a acceptée et les corriger sans redéployer.

```mermaid
erDiagram
    OUTBOX_EVENT {
        uuid id PK
        string module "ex. order"
        string type "ex. OrderPaid"
        uuid aggregate_id
        jsonb payload
        timestamptz occurred_at
        timestamptz published_at "nullable"
        int attempts
    }
    LEGAL_TEXT {
        uuid id PK
        string kind "withdrawal_waiver_digital, withdrawal_waiver_service, subscription_terms, terms_of_sale"
        string version
        string locale "fr-FR"
        text content
        string content_hash
        timestamptz effective_from
        timestamptz effective_to "nullable"
    }
```

---

## 5. Types de produits, livraison et abonnements

CommerceHub vend trois **types de produits** : physiques, numériques et services. Le type dit ce qu'est le produit ; le **mode de livraison** de chaque variante dit comment le client le reçoit. L'**abonnement** est un mode de vente à part : il s'applique à n'importe quel type (une box physique mensuelle, un accès en ligne, une prestation récurrente).

### 5.1 Types et modes de livraison

| Type (`PRODUCT.type`) | Mode de livraison (`PRODUCT_VARIANT.delivery_method`) | Ce que reçoit le client | Ce qui limite la vente | Adresse de livraison | Module qui livre |
|---|---|---|---|---|---|
| `physical` | `shipment` | Un colis | Stock par entrepôt (STOCK_LEVEL) | Oui | fulfillment |
| `digital` | `download` | Un lien de téléchargement signé (e-book, modèle, logiciel) | Rien (illimité), sauf limite de téléchargements par achat | Non | entitlement |
| `digital` | `license_key` | Une clé de licence | Nombre de clés disponibles (LICENSE_KEY) | Non | entitlement |
| `digital` | `online_access` | Un accès à un contenu en ligne, par exemple un cours sur LearnHub | Rien, sauf durée d'accès | Non | entitlement |
| `service` | `service` | Une prestation (consultation, accompagnement, installation), sur rendez-vous ou non | Capacité des créneaux (AVAILABILITY_SLOT) | Seulement si la prestation a lieu chez le client | booking |

Un produit peut combiner plusieurs modes à travers ses variantes (par exemple un livre en version papier `shipment` et en version e-book `download`) : le mode est donc porté par la **variante**, et le type du produit sert surtout au classement, à la fiscalité (`tax_code`) et à l'affichage.

### 5.2 Les abonnements

- Un **plan d'abonnement** (SELLING_PLAN) rattaché à une variante définit la fréquence (`interval`, `interval_count`), l'éventuelle période d'essai et le prix récurrent.
- À l'achat, le client souscrit un **abonnement** (SUBSCRIPTION). Chaque période payée est un **cycle** (SUBSCRIPTION_CYCLE).
- **Chaque cycle payé crée une commande de renouvellement** (ORDER) : l'historique reste homogène, et la livraison suit le même chemin qu'un achat unique (un colis pour une box, la prolongation d'un accès en ligne, une nouvelle prestation).
- La facturation récurrente s'appuie sur Stripe Billing (abonnements et factures Stripe), synchronisé par webhooks ; CommerceHub garde son propre modèle pour comprendre et piloter le cycle de vie (choix à confirmer, voir section 9).

### 5.3 Modules et entités ajoutés

| Module | Entités | Rôle |
|---|---|---|
| catalog (étendu) | `PRODUCT.type`, `PRODUCT.tax_code`, `PRODUCT_VARIANT.delivery_method` | Décrire ce qui est vendu et comment c'est livré |
| entitlement (nouveau) | DIGITAL_ASSET, LICENSE_KEY, ENTITLEMENT | Livrer le numérique : fichiers, clés, accès en ligne ; révoquer en cas de remboursement ou de fin d'abonnement |
| booking (nouveau) | SERVICE_OFFERING, AVAILABILITY_SLOT, SERVICE_BOOKING | Décrire les prestations, leurs créneaux et les rendez-vous |
| subscription (nouveau) | SELLING_PLAN, SUBSCRIPTION, SUBSCRIPTION_CYCLE | Vendre et renouveler des abonnements |
| order (étendu) | `ORDER_LINE.delivery_method`, `ORDER_LINE.selling_plan_id`, `ORDER.kind`, `ORDER.tax_country`, `ORDER.tax_evidence`, ORDER_CONSENT | Copier le mode de livraison au moment de l'achat ; distinguer achat et renouvellement ; conserver les preuves fiscales et les accords du client |
| shared (étendu) | LEGAL_TEXT | Versionner les textes juridiques affichés au client |
| cart (étendu) | `CART_LINE.selling_plan_id` | Ajouter une variante en achat unique ou en abonnement |

### 5.4 Diagramme entité-relation des types de produits (Mermaid)

```mermaid
erDiagram
    PRODUCT ||--|{ PRODUCT_VARIANT : "se décline en"

    PRODUCT_VARIANT ||..o{ DIGITAL_ASSET : "réf."
    PRODUCT_VARIANT ||..o{ LICENSE_KEY : "réf."
    PRODUCT_VARIANT ||..o| SERVICE_OFFERING : "réf."
    PRODUCT_VARIANT ||..o{ SELLING_PLAN : "réf."

    DIGITAL_ASSET ||--o{ ENTITLEMENT : "donne accès via"
    ENTITLEMENT ||--o| LICENSE_KEY : "attribue"
    SERVICE_OFFERING ||--o{ AVAILABILITY_SLOT : "propose"
    AVAILABILITY_SLOT |o--o{ SERVICE_BOOKING : "réservé par"
    SERVICE_OFFERING ||--o{ SERVICE_BOOKING : "concerne"
    SELLING_PLAN ||--o{ SUBSCRIPTION : "souscrit en"
    SUBSCRIPTION ||--o{ SUBSCRIPTION_CYCLE : "facturé par"

    ORDER_LINE ||..o{ ENTITLEMENT : "livre"
    ORDER_LINE ||..o| SERVICE_BOOKING : "livre"
    SUBSCRIPTION_CYCLE |o..o| ORDER : "crée"
    SUBSCRIPTION |o..o{ ENTITLEMENT : "prolonge"

    PRODUCT {
        uuid id PK
        string type "physical, digital, service"
        string tax_code "code fiscal Stripe Tax"
    }
    PRODUCT_VARIANT {
        uuid id PK
        uuid product_id FK
        string sku UK
        string delivery_method "shipment, download, license_key, online_access, service"
    }
    DIGITAL_ASSET {
        uuid id PK
        uuid variant_id "réf. catalog"
        string kind "file, online_access"
    }
    LICENSE_KEY {
        uuid id PK
        uuid variant_id "réf. catalog"
        string status "available, assigned, revoked"
    }
    ENTITLEMENT {
        uuid id PK
        uuid customer_id "réf. customer"
        string kind "download, license_key, online_access"
        string status "active, expired, revoked"
    }
    SERVICE_OFFERING {
        uuid id PK
        uuid variant_id UK "réf. catalog"
        int duration_minutes
    }
    AVAILABILITY_SLOT {
        uuid id PK
        uuid offering_id FK
        timestamptz starts_at
    }
    SERVICE_BOOKING {
        uuid id PK
        uuid offering_id FK
        string status "requested, confirmed, completed, canceled, no_show"
    }
    SELLING_PLAN {
        uuid id PK
        uuid variant_id "réf. catalog"
        string interval "week, month, year"
    }
    SUBSCRIPTION {
        uuid id PK
        uuid selling_plan_id FK
        string status "trialing, active, past_due, paused, canceled"
    }
    SUBSCRIPTION_CYCLE {
        uuid id PK
        uuid subscription_id FK
        string invoice_ref UK "Stripe Invoice"
    }
    ORDER_LINE {
        uuid id PK
        string delivery_method "copie"
    }
    ORDER {
        uuid id PK
        string kind "purchase, renewal"
    }
```

Les champs complets de ces tables sont dans l'ERD complet (section 4).

### 5.5 Règles de gestion

| Sujet | Règle |
|---|---|
| Cohérence type / mode | `physical` impose `shipment` ; `digital` impose `download`, `license_key` ou `online_access` ; `service` impose `service` |
| Disponibilité | `shipment` : stock d'entrepôt ; `license_key` : clés disponibles ; `service` : places restantes sur les créneaux ; `download` et `online_access` : toujours disponibles |
| Adresse au checkout | L'adresse de livraison n'est demandée que si au moins une ligne a le mode `shipment` (ou une prestation chez le client). Le pays de facturation est toujours demandé (fiscalité) |
| Déclenchement de la livraison | Toujours à la réception de `order.paid` (achat ou renouvellement), jamais avant le paiement confirmé |
| Livraison numérique | Création d'un ENTITLEMENT par ligne : lien signé et limité pour `download`, attribution d'une LICENSE_KEY pour `license_key`, ouverture de l'accès chez le fournisseur (par exemple LearnHub) pour `online_access` |
| Prestation | Création d'un SERVICE_BOOKING `requested` ; le créneau est choisi au checkout ou confirmé ensuite par le marchand (à trancher, section 9) |
| Remboursement | Révoque les ENTITLEMENT de la ligne (et la clé de licence), annule le rendez-vous s'il n'a pas eu lieu |
| Abonnement | Un cycle payé crée une commande `renewal` et prolonge les accès ; un cycle impayé fait passer l'abonnement en `past_due` ; la résiliation coupe les accès à la fin de la période payée |
| Fiscalité | Chaque produit porte un `tax_code` transmis à Stripe Tax. La commande enregistre le pays retenu pour la TVA (`tax_country`) et ses preuves (`tax_evidence`). Les services électroniques vendus à des particuliers sont en principe taxés dans le pays de l'acheteur, avec un seuil annuel de 10 000 € HT de ventes transfrontières en dessous duquel une petite entreprise établie dans un seul pays peut appliquer sa TVA nationale : règles et régime de TVA de l'entreprise **à faire valider par un expert-comptable** (voir feuille-de-route.md, section 6.6) |
| Droit de rétractation | Pour un contenu numérique sans support matériel, ou une prestation pleinement exécutée avant la fin du délai, l'exception au droit de rétractation suppose l'accord préalable exprès du client et la reconnaissance de la perte de ce droit. Le checkout propose deux choix : accès immédiat (avec accord, enregistré dans ORDER_CONSENT avec la version du texte, puis confirmé par e-mail) ou accès différé à la fin du délai de 14 jours (ENTITLEMENT `pending`). Libellés **à faire valider** par un juriste |
| Accès différé | Sans renonciation, l'accès numérique est créé en `pending` avec `available_at` = date de paiement + 14 jours, puis activé automatiquement ; une rétractation dans ce délai le révoque et déclenche le remboursement |

---

## 6. Dictionnaire des entités

| Table | Module | Rôle | Construite en |
|---|---|---|---|
| CATEGORY | catalog | Arborescence de classement des produits | N1 |
| PRODUCT | catalog | Fiche produit (titre, statut, attributs) | N0 (minimal), N1 |
| PRODUCT_CATEGORY | catalog | Jointure produit / catégorie (n:n) | N1 |
| PRODUCT_OPTION | catalog | Option d'un produit (taille, couleur...) | N1 |
| PRODUCT_OPTION_VALUE | catalog | Valeur possible d'une option (M, rouge...) | N1 |
| PRODUCT_VARIANT | catalog | Unité vendable, porte le SKU | N1 |
| VARIANT_OPTION_VALUE | catalog | Combinaison de valeurs d'options d'une variante | N1 |
| PRODUCT_MEDIA | catalog | Images d'un produit, stockées sur R2 | N1 |
| PRICE_LIST | pricing | Liste de prix (base, promotionnelle, par groupe) | N5 (une liste de base dès N0) |
| PRICE | pricing | Prix d'une variante dans une liste et une devise | N0 (minimal), N5 |
| PROMOTION | promotion | Promotion ou code promo | N5 |
| PROMOTION_RULE | promotion | Condition ou cible d'une promotion | N5 |
| WAREHOUSE | inventory | Entrepôt | N4 |
| STOCK_LEVEL | inventory | Stock d'une variante dans un entrepôt | N4 |
| RESERVATION | inventory | Réservation temporaire de stock | N4 |
| CUSTOMER | customer | Client, invité ou avec compte | N2 |
| ADDRESS | customer | Adresse de livraison ou de facturation | N2 |
| CART | cart | Panier | N0 (minimal), N2 |
| CART_LINE | cart | Ligne de panier, avec prix figé | N0 (minimal), N2 |
| ORDER | order | Commande et ses totaux | N0 (minimal), N3 |
| ORDER_LINE | order | Ligne de commande, copie du produit acheté | N0 (minimal), N3 |
| ADJUSTMENT | order | Remise ou taxe appliquée à une ligne | N5 |
| ORDER_EVENT | order | Historique des événements d'une commande | N3 |
| PAYMENT | payment | Paiement Stripe et ses montants | N0 (minimal), N3 |
| REFUND | payment | Remboursement total ou partiel | N3 |
| FULFILLMENT | fulfillment | Expédition (colis, suivi) | N6 |
| FULFILLMENT_LINE | fulfillment | Ligne de commande expédiée et sa quantité | N6 |
| RETURN | fulfillment | Retour client | N6 |
| RETURN_LINE | fulfillment | Ligne expédiée retournée et sa quantité | N6 |
| DIGITAL_ASSET | entitlement | Fichier à télécharger ou contenu en ligne rattaché à une variante | N6 |
| LICENSE_KEY | entitlement | Clé de licence, attribuée une seule fois | N6 |
| ENTITLEMENT | entitlement | Droit d'accès d'un client : téléchargement, clé ou accès en ligne | N6 |
| SERVICE_OFFERING | booking | Description d'une prestation vendue (durée, lieu, rendez-vous) | N6 |
| AVAILABILITY_SLOT | booking | Créneau proposé pour une prestation, avec sa capacité | N6 |
| SERVICE_BOOKING | booking | Rendez-vous ou prestation commandée par un client | N6 |
| SELLING_PLAN | subscription | Plan d'abonnement d'une variante (fréquence, essai, prix) | N6b |
| SUBSCRIPTION | subscription | Abonnement d'un client | N6b |
| SUBSCRIPTION_CYCLE | subscription | Période facturée d'un abonnement, liée à une commande de renouvellement | N6b |
| ORDER_CONSENT | order | Accord donné par le client au checkout (renonciation, conditions d'abonnement), avec la version du texte et l'heure | N6 |
| OUTBOX_EVENT | shared | Événement à publier (transactional outbox) | N0 (simple), N3 |
| LEGAL_TEXT | shared | Texte juridique versionné affiché au client | N6 |

---

## 7. Cycles de vie

Les statuts ci-dessous sont une **proposition de départ** pour N3 : ils seront confrontés à Saleor et Medusa, puis tranchés dans un ADR.

### 7.1 Commande (ORDER.status)

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> pending_payment : checkout validé
    pending_payment --> paid : webhook paiement réussi
    pending_payment --> canceled : paiement échoué ou abandon
    paid --> processing : préparation lancée
    processing --> shipped : toutes les lignes expédiées
    shipped --> completed : livraison confirmée
    paid --> canceled : annulation (remboursement)
    processing --> canceled : annulation (remboursement)
    completed --> [*]
    canceled --> [*]
```

### 7.2 Paiement (PAYMENT.status)

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> authorized : autorisation Stripe
    pending --> captured : capture immédiate
    pending --> failed
    authorized --> captured : capture
    authorized --> canceled : autorisation annulée
    captured --> partially_refunded : remboursement partiel
    captured --> refunded : remboursement total
    partially_refunded --> refunded : solde remboursé
    failed --> [*]
    canceled --> [*]
    refunded --> [*]
```

### 7.3 Panier (CART.status)

```mermaid
stateDiagram-v2
    [*] --> active
    active --> completed : converti en commande
    active --> abandoned : expiré
    completed --> [*]
    abandoned --> [*]
```

### 7.4 Droit d'accès numérique (ENTITLEMENT.status)

```mermaid
stateDiagram-v2
    [*] --> active : order.paid avec renonciation
    [*] --> pending : order.paid sans renonciation
    pending --> active : fin du délai de rétractation (available_at)
    pending --> revoked : rétractation du client
    active --> expired : durée écoulée ou limite de téléchargements atteinte
    active --> revoked : remboursement ou fin d'abonnement
    expired --> active : renouvellement d'abonnement
    expired --> [*]
    revoked --> [*]
```

### 7.5 Rendez-vous de prestation (SERVICE_BOOKING.status)

```mermaid
stateDiagram-v2
    [*] --> requested : order.paid
    requested --> confirmed : créneau validé
    requested --> canceled : annulation ou remboursement
    confirmed --> completed : prestation réalisée
    confirmed --> canceled : annulation dans les délais
    confirmed --> no_show : client absent
    completed --> [*]
    canceled --> [*]
    no_show --> [*]
```

### 7.6 Abonnement (SUBSCRIPTION.status)

```mermaid
stateDiagram-v2
    [*] --> trialing : souscription avec essai
    [*] --> active : souscription payée
    trialing --> active : premier paiement réussi
    active --> past_due : paiement de renouvellement échoué
    past_due --> active : paiement régularisé
    past_due --> canceled : échecs répétés
    active --> paused : mise en pause
    paused --> active : reprise
    active --> canceled : résiliation (immédiate ou en fin de période)
    canceled --> [*]
```

---

## 8. Contraintes et invariants

| Entité | Contrainte | Où elle est garantie |
|---|---|---|
| PRODUCT_VARIANT | `sku` unique ; une combinaison de valeurs d'options unique par produit | Index unique + validation dans le domaine |
| CATEGORY | Pas de cycle dans l'arbre | Domaine (et test) |
| PRICE | `amount >= 0` ; un seul prix par variante, liste, devise et quantité minimale | `CHECK` + index unique |
| STOCK_LEVEL | `on_hand >= 0`, `reserved >= 0`, `reserved <= on_hand` | `CHECK` + verrou (N4) |
| RESERVATION | `quantity > 0` ; `cart_id` ou `order_id` renseigné | `CHECK` |
| CART_LINE, ORDER_LINE | `quantity > 0` | `CHECK` |
| ORDER | `total = subtotal - discount_total + tax_total + shipping_total` ; `cart_id` unique (une commande par panier) | Domaine + index unique |
| ORDER | Transitions de statut limitées à la machine à états | Domaine (N3) |
| REFUND | Somme des remboursements `<= captured_amount` du paiement | Domaine + verrou sur le paiement |
| FULFILLMENT_LINE | Quantité expédiée cumulée `<=` quantité commandée | Domaine (N6) |
| RETURN_LINE | Quantité retournée cumulée `<=` quantité expédiée | Domaine (N6) |
| PROMOTION | `usage_count <= usage_limit` | Domaine + verrou |
| PRODUCT, PRODUCT_VARIANT | Le mode de livraison est cohérent avec le type du produit (section 5.5) | Domaine |
| LICENSE_KEY | Une clé n'est attribuée qu'une fois ; pas de vente si aucune clé `available` | Index unique partiel + verrou (comme le stock) |
| ENTITLEMENT | `downloads_count <= download_limit` ; aucun accès après `expires_at` ou si `revoked` ; aucun accès avant `available_at` tant que le statut est `pending` | Domaine |
| ORDER_CONSENT | Un accès numérique immédiat (`active` dès le paiement) exige un accord `withdrawal_waiver_digital` sur la commande ; une prestation qui commence avant la fin du délai exige `withdrawal_waiver_service` ; `text_version` existe dans LEGAL_TEXT | Domaine |
| ORDER | `tax_country` est renseigné dès qu'une ligne est taxable selon le pays de l'acheteur, avec au moins un élément de preuve dans `tax_evidence` | Domaine |
| AVAILABILITY_SLOT | `booked <= capacity` | `CHECK` + verrou |
| SERVICE_BOOKING | Le créneau appartient à la même prestation ; respect du délai minimal ; sans accord `withdrawal_waiver_service`, la prestation ne commence pas avant la fin du délai de rétractation | Domaine |
| SUBSCRIPTION_CYCLE | `invoice_ref` unique : un webhook rejoué ne crée pas deux cycles | Index unique |
| SUBSCRIPTION | Un seul abonnement actif par client et par plan (proposé) | Index unique partiel |
| OUTBOX_EVENT | Écrit dans la même transaction que le changement d'état | Unit of Work |

---

## 9. Choix à trancher

Ces choix seront tranchés par ADR, au niveau indiqué :

- Attributs produit : JSONB (proposé ci-dessus) ou EAV (N1).
- Prix figé à l'ajout au panier ou recalculé au checkout (N2).
- Statuts exacts de la commande et du paiement (N3).
- Réservation au checkout ou au paiement, durée d'expiration (N4).
- Remise répartie par ligne (proposé ci-dessus avec ADJUSTMENT) ou portée par la commande (N5).
- Préparation comptable : voir les choix propres à la section 11.6.
- Modèle de canal (N7) : la table CHANNEL et ses liens vers PRICE, STOCK_LEVEL et PRODUCT ne sont pas encore modélisés.
- Abonnements : s'appuyer sur Stripe Billing (proposé) ou écrire son propre moteur de facturation récurrente (plus formateur, beaucoup plus long) (N6b).
- Paniers mixtes : autoriser un abonnement et des achats uniques dans le même panier, ou imposer un panier dédié à l'abonnement (plus simple au départ) (N6b).
- Prestations : choix du créneau au checkout, ou demande puis confirmation par le marchand (N6).
- Accès en ligne via LearnHub : webhook sortant reçu par LearnHub, ou appel direct de l'API de LearnHub par un adaptateur (N6, puis N8).
- Clés de licence : chiffrement au repos et gestion du secret de chiffrement (N6).
- Durée de validité des liens de téléchargement et nombre de téléchargements par défaut (N6).
- Preuves de localisation du client pour la TVA : quels éléments retenir et combien (pays de facturation, pays de la carte, adresse IP), à valider avec l'expert-comptable (N5).
- Proposer ou non l'accès différé pour tous les produits numériques, ou seulement l'accès immédiat avec renonciation (N6).

---

## 10. Faire évoluer le modèle

1. **Modéliser seul d'abord** (étape 1 de la méthode WebTech Forge) : modifier ce document sur une branche avant d'écrire le code.
2. **Écrire la migration Alembic** correspondante, sans clé étrangère entre schémas de modules différents.
3. **Tester les invariants** de la section 8 touchés par le changement.
4. **Comparer avec Saleor et Medusa**, puis consigner la décision dans un ADR qui renvoie à ce document.
5. **Mettre à jour le Whiteboard** (page « Modélisation ») et, si besoin, le rendu de l'ERD complet, pour qu'ils restent alignés sur ce document.

---

## 11. Préparation comptable

> Section ajoutée en décembre 2026. Elle ne modifie aucune table décrite plus haut : elle propose des **extensions**, à appliquer au niveau indiqué, quand ce niveau sera construit.

### 11.1 Principe : enregistrer les faits, pas les écritures

CommerceHub n'a pas de module comptable et n'en aura pas. Il ne connaît ni le plan comptable, ni les comptes, ni les écritures. En revanche, il enregistre **chaque fait économique avec assez de détail** pour qu'un logiciel comptable (Pennylane, Sage, Accounting Studio...) ou un futur module en déduise les écritures sans revenir vers le marchand.

La frontière est la même qu'avec LearnHub : CommerceHub publie des faits, un **connecteur** placé à l'extérieur les traduit. Le mapping vers les comptes vit dans ce connecteur, jamais dans les modules métier.

**Test d'acceptation** : chaque ligne du tableau ci-dessous doit pouvoir être produite par un connecteur à partir des seules données de CommerceHub. Les numéros de comptes viennent du catalogue PCG 2026 et servent uniquement d'illustration : ils ne sont stockés nulle part dans CommerceHub.

| Fait enregistré par CommerceHub | Ce qu'un connecteur en déduirait (exemple PCG) |
|---|---|
| Facture émise, ligne de marchandise | 411 Clients au débit ; 707 Ventes de marchandises et 4457 TVA collectée au crédit |
| Facture émise, ligne de service ou de service numérique | même schéma avec 706 Prestations de services |
| Frais de port facturés | ligne de produit séparée, au même taux de TVA que la vente principale |
| Remise accordée | 709 ou 7097 Rabais, remises et ristournes accordés, ou vente nette selon la politique du cabinet |
| Paiement encaissé par Stripe | 512 Banques (ou compte d'attente Stripe) au débit, 411 au crédit ; commission en 627 Services bancaires |
| Virement Stripe reçu | transfert du compte d'attente Stripe vers 512 Banques |
| Avoir émis après remboursement | contre-passation de la facture d'origine, à hauteur de l'avoir |
| Ligne payée dont la vente n'est pas encore acquise (accès différé, abonnement payé d'avance) | 487 Produits constatés d'avance à la clôture, calculé avec la période de service |

### 11.2 Les huit primitives

| # | Primitive | Où | Niveau | Ce qu'elle rend possible |
|---|---|---|---|---|
| 1 | Montant décomposé et figé, ligne par ligne (TAX_LINE) | order | N5 | TVA collectée par taux et par pays, déclaration OSS, arrondi reproductible |
| 2 | Nature de revenu neutre (`revenue_category`) et frais facturés en lignes propres (ORDER_CHARGE) | catalog, order | N1, N6 | Choix du compte de produit par le connecteur (706, 707, ports facturés...) |
| 3 | Documents de vente légaux : facture et avoir, numérotation continue (SALES_DOCUMENT, SALES_DOCUMENT_LINE, DOCUMENT_SEQUENCE) | order | N5 | Pièce justificative, facturation électronique et e-reporting |
| 4 | Dates du fait générateur et période de service | order | N6 | Rattachement du chiffre d'affaires à la bonne période, produits constatés d'avance |
| 5 | Flux d'argent séparés : brut, commission, net, virement (BALANCE_TRANSACTION, PAYOUT) | payment | N3, N5 | Rapprochement bancaire, comptabilisation des frais Stripe |
| 6 | Identité fiscale de l'acheteur (CUSTOMER_TAX_PROFILE) et copie figée sur la facture | customer, order | N5 | Autoliquidation entre entreprises de l'UE, acheminement des factures électroniques |
| 7 | Événements financiers complets (voir interfaces.md, section 13) | tous | N3 à N6 | Alimentation du connecteur sans requête dans les bases des modules |
| 8 | Références externes génériques (EXTERNAL_REF) | shared | N8 | Synchronisation idempotente avec un ou plusieurs logiciels externes |

### 11.3 Tables proposées

Neuf tables nouvelles. Une fois construites, elles porteraient le modèle de 41 à 50 tables. Les FK restent internes à un module ; les liens vers un autre module sont de simples références.

```mermaid
erDiagram
    ORDER ||--o{ TAX_LINE : "détaille la TVA"
    ADJUSTMENT ||--o| TAX_LINE : "précise une taxe"
    ORDER ||--o{ ORDER_CHARGE : "frais facturés"
    ORDER ||--o{ SALES_DOCUMENT : "facture et avoirs"
    SALES_DOCUMENT ||--|{ SALES_DOCUMENT_LINE : contient
    SALES_DOCUMENT ||--o{ SALES_DOCUMENT : "avoir corrige facture"
    DOCUMENT_SEQUENCE ||--o{ SALES_DOCUMENT : numérote
    PAYOUT ||--o{ BALANCE_TRANSACTION : regroupe
    PAYMENT ||..o{ BALANCE_TRANSACTION : "source (paiement)"
    REFUND ||..o{ BALANCE_TRANSACTION : "source (remboursement)"
    CUSTOMER ||--o| CUSTOMER_TAX_PROFILE : "identité fiscale"

    TAX_LINE {
        uuid id PK
        uuid order_id FK
        uuid order_line_id FK "nullable"
        uuid order_charge_id FK "nullable"
        uuid adjustment_id FK "UK, nullable"
        string tax_code "nature fiscale, ex. txcd_10000000"
        string country "ISO 3166"
        string regime "domestic, oss, reverse_charge, export, exempt"
        numeric rate "ex. 20.000, jamais de flottant"
        bigint taxable_amount "base, centimes"
        bigint tax_amount "centimes, arrondi par ligne"
        string calculation_ref "calcul Stripe Tax, nullable"
    }
    ORDER_CHARGE {
        uuid id PK
        uuid order_id FK
        string kind "shipping, handling"
        string label "copie au moment de l'achat"
        string revenue_category "shipping_fee, other"
        bigint amount "HT, centimes"
    }
    SALES_DOCUMENT {
        uuid id PK
        uuid order_id FK
        string kind "invoice, credit_note"
        uuid sequence_id FK
        string number UK "ex. FA-2027-000042"
        uuid corrects_document_id FK "avoir : facture d'origine, nullable"
        uuid refund_id "réf. payment, nullable"
        string currency
        bigint subtotal
        bigint discount_total
        bigint tax_total
        bigint total
        jsonb seller_snapshot "identité légale du vendeur"
        jsonb buyer_snapshot "identité fiscale et adresse de facturation"
        jsonb tax_summary "totaux par pays, régime et taux"
        string document_key "PDF dans R2"
        string e_invoice_ref "plateforme agréée, nullable"
        string status "issued, transmitted, rejected"
        timestamptz issued_at
    }
    SALES_DOCUMENT_LINE {
        uuid id PK
        uuid document_id FK
        uuid order_line_id FK "nullable"
        uuid order_charge_id FK "nullable"
        string description "copie"
        string revenue_category "copie"
        int quantity
        bigint unit_amount
        bigint discount_amount
        bigint taxable_amount
        numeric tax_rate
        bigint tax_amount
        bigint total
        timestamptz service_period_start "nullable"
        timestamptz service_period_end "nullable"
    }
    DOCUMENT_SEQUENCE {
        uuid id PK
        string series UK "ex. FA-2027, AV-2027"
        string kind "invoice, credit_note"
        bigint next_value
    }
    BALANCE_TRANSACTION {
        uuid id PK
        string provider_ref UK "Stripe balance transaction"
        string source_type "payment, refund, fee, adjustment"
        uuid source_id "réf. PAYMENT ou REFUND, nullable"
        uuid payout_id FK "nullable tant que non versé"
        bigint gross_amount
        bigint fee_amount
        bigint net_amount
        string currency
        timestamptz available_on
    }
    PAYOUT {
        uuid id PK
        string provider_ref UK "Stripe Payout"
        bigint amount "net versé"
        string currency
        string status "pending, paid, failed"
        timestamptz arrival_date
    }
    CUSTOMER_TAX_PROFILE {
        uuid id PK
        uuid customer_id FK "UK"
        string buyer_type "individual, business"
        string legal_name "nullable"
        string vat_number "nullable"
        timestamptz vat_number_checked_at "contrôle VIES, nullable"
        string siren "nullable"
        string country "ISO 3166"
    }
    EXTERNAL_REF {
        uuid id PK
        string entity_type "ex. sales_document, payout, customer"
        uuid entity_id
        string system "ex. pennylane, accounting_studio, learnhub"
        string external_id
        string payload_hash "détecte un changement à resynchroniser"
        timestamptz synced_at
    }
```

### 11.4 Colonnes ajoutées à des tables existantes

Les tables existantes ne sont pas réécrites ici. Au niveau indiqué, la migration ajoutera ces colonnes :

| Table | Colonne ajoutée | Niveau | Rôle |
|---|---|---|---|
| PRODUCT_VARIANT | `revenue_category` : `goods`, `service`, `digital_service`, `subscription` | N1 | Nature du revenu, indépendante du compte comptable |
| ORDER_LINE | `revenue_category` | N3 | Copie au moment de l'achat |
| ORDER_LINE | `service_period_start`, `service_period_end` | N6, N6b | Période couverte par un accès, une prestation ou un cycle d'abonnement |
| ORDER_LINE | `recognized_at` | N6 | Date où la vente est acquise : expédition, activation de l'accès, prestation réalisée |

`recognized_at` est renseigné par le module order en écoutant les événements de livraison (`fulfillment.shipped`, `entitlement.activated`, `booking.completed`), comme les autres consommateurs : il ne lit jamais les tables des autres modules.

### 11.5 Règles de gestion et invariants

| Entité | Règle | Où elle est garantie |
|---|---|---|
| SALES_DOCUMENT | Un document émis est **immuable** ; toute correction passe par un avoir (`kind = credit_note`) qui pointe vers la facture d'origine | Domaine, aucune route de modification |
| SALES_DOCUMENT | Somme des avoirs d'une facture `<=` total de la facture | Domaine + verrou sur la facture |
| SALES_DOCUMENT | Totaux = somme des lignes ; `tax_summary` = regroupement des lignes par pays, régime et taux | Domaine + test |
| DOCUMENT_SEQUENCE | Numérotation **continue, sans trou** : le numéro est réservé en verrouillant la ligne de la série dans la transaction qui émet le document. Une séquence PostgreSQL ne convient pas, car elle laisse des trous en cas d'annulation | Verrou `SELECT ... FOR UPDATE` + index unique sur `number` |
| TAX_LINE | Somme des `tax_amount` d'une commande = `ORDER.tax_total` ; une TAX_LINE liée à un ADJUSTMENT a le même montant que lui | Domaine + test |
| TAX_LINE | L'arrondi est fait par ligne puis figé : les totaux se calculent en additionnant des montants déjà arrondis, jamais en recalculant | Domaine |
| BALANCE_TRANSACTION | `net_amount = gross_amount - fee_amount` ; somme des `net_amount` d'un virement = `PAYOUT.amount` | `CHECK` + rapprochement à la réception du virement |
| ORDER_LINE | `recognized_at` est renseigné une seule fois ; un événement rejoué ne le change pas | Domaine (consommateur idempotent) |
| SALES_DOCUMENT | `buyer_snapshot` et `seller_snapshot` sont copiés à l'émission : modifier ensuite le profil fiscal du client ne change pas une facture émise | Domaine |
| EXTERNAL_REF | Une seule référence par entité et par système externe | Index unique (`entity_type`, `entity_id`, `system`) |

### 11.6 Choix à trancher

- **Factures d'abonnement** : la facture légale est émise par CommerceHub (SALES_DOCUMENT, numérotation propre) et la facture Stripe reste un objet technique, ou bien on s'appuie sur la numérotation de Stripe Billing (N6b).
- **Clients particuliers** : facture émise systématiquement, ou sur demande avec un simple justificatif de commande (N5).
- **Facturation électronique** : format produit (Factur-X, UBL ou CII), choix de la plateforme agréée, et part du travail laissée au logiciel comptable (N9 ou au moment d'une vente réelle).
- **Franchise en base de TVA** : si WebTech Solutions en relève, les factures portent la mention prévue et TAX_LINE enregistre le régime `exempt` (à confirmer avec l'expert-comptable).
- **Liste des natures de revenu** : les quatre valeurs proposées suffisent-elles, ou faut-il distinguer la formation et l'accès en ligne (N1, à revoir en N6).
- **Durée de conservation** des documents de vente et des preuves associées (10 ans pour les pièces comptables, à confirmer).

À valider par un expert-comptable avant toute vente réelle : le choix des natures de revenu, le traitement des frais de port, des remises et des paiements reçus avant livraison, et le format des factures.

---

## 12. Moyens de paiement

Décision du 19 décembre 2026. Le détail des écrans est dans ecrans.md, section 10, et les contrats dans interfaces.md, section 14.

### 12.1 Principe

- **Un seul prestataire : Stripe.** Les autres moyens sont activés dans Stripe et proposés par le même Payment Element. Il n'y a donc qu'un flux de webhooks et qu'un rapprochement, et les primitives comptables de la section 11 (BALANCE_TRANSACTION, PAYOUT) restent valables pour tous les moyens.
- **Les moyens retenus :**

| Moyen (`PAYMENT.method`) | Produits concernés | Confirmation | Niveau |
|---|---|---|---|
| `card` : carte bancaire, avec Apple Pay et Google Pay comme portefeuilles (`PAYMENT.wallet`) | Tous, abonnements compris | Immédiate | N0 (carte), N3 (portefeuilles) |
| `paypal` : PayPal, traité par Stripe | Tous, abonnements compris | Immédiate | N3 |
| `bank_transfer` : virement bancaire du client vers un IBAN virtuel fourni par Stripe | Paniers qui contiennent une prestation, sous conditions (section 12.5) | 1 à 3 jours ouvrés | N6 |

- **Vocabulaire.** Le « virement bancaire du client » va du client vers la boutique. Il ne faut pas le confondre avec les virements de Stripe vers le compte bancaire du marchand (PAYOUT, section 11).
- **Hors périmètre pour l'instant :** prélèvement SEPA, paiement en plusieurs fois.

### 12.2 Colonnes ajoutées

| Table | Colonne | Type | Rôle | Niveau |
|---|---|---|---|---|
| PAYMENT | `method` | string | `card`, `paypal`, `bank_transfer` : moyen utilisé, renvoyé par Stripe | N3 |
| PAYMENT | `wallet` | string, nullable | `apple_pay`, `google_pay` quand la carte vient d'un portefeuille | N3 |
| PAYMENT | `amount_received` | bigint | Montant déjà reçu par virement (égal au montant dû pour les autres moyens une fois capturé) | N6 |
| PAYMENT | `expires_at` | timestamptz, nullable | Date limite de réception du virement | N6 |
| PAYMENT | `transfer_instructions` | jsonb, nullable | IBAN virtuel, BIC, titulaire, référence et montant à virer, tels que renvoyés par Stripe | N6 |
| CUSTOMER | `provider_customer_ref` | string, nullable, unique | Identifiant du client chez Stripe. Le virement l'exige ; les abonnements (N6b) en ont aussi besoin | N6 |

### 12.3 Table ajoutée : SLOT_HOLD (module booking)

Un créneau payé par virement doit être retenu pendant l'attente des fonds. C'est le même problème que la réservation de stock (RESERVATION, N4), appliqué à la capacité d'un créneau.

```mermaid
erDiagram
    SERVICE_SLOT ||--o{ SLOT_HOLD : "retenu par"
    SLOT_HOLD {
        uuid id PK
        uuid slot_id FK
        uuid order_id "réf. order"
        uuid order_line_id "réf. order"
        string status "active, converted, released"
        string release_reason "expired, canceled, nullable"
        timestamptz expires_at
        timestamptz created_at
    }
```

- Une retenue `active` compte dans la capacité occupée du créneau, comme un rendez-vous.
- À `order.paid`, la retenue passe à `converted` et le rendez-vous (SERVICE_BOOKING) est créé : la règle « aucun rendez-vous avant la confirmation du paiement » ne change pas.
- Une retenue est aussi posée pendant un paiement immédiat, pour la durée de validité de la commande en attente : elle évite qu'un autre client prenne le créneau entre la validation et le webhook.

### 12.4 Cycle de vie du paiement complété

Le cycle de la section 7.2 gagne un statut, `awaiting_transfer` :

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> captured : carte, portefeuille, PayPal
    pending --> awaiting_transfer : virement choisi, instructions émises
    awaiting_transfer --> awaiting_transfer : virement partiel reçu
    awaiting_transfer --> captured : montant reçu en totalité
    awaiting_transfer --> canceled : date limite dépassée
    pending --> failed
    captured --> [*]
    canceled --> [*]
    failed --> [*]
```

La commande reste `pending_payment` tant que le paiement est `awaiting_transfer`. À l'expiration, elle passe à `canceled` et la retenue de créneau est libérée.

### 12.5 Règles de gestion et invariants

| Règle | Où elle est vérifiée |
|---|---|
| Le virement n'est proposé que si le panier contient au moins une ligne `service` et si le créneau le plus proche commence au moins 5 jours après la validation | module payment, à la liste des moyens disponibles |
| Le virement n'est jamais proposé pour une ligne en abonnement | module payment |
| Date limite d'un virement : 3 jours ouvrés après la validation ; `PAYMENT.expires_at = SLOT_HOLD.expires_at` | modules payment et booking |
| Toute la commande attend le virement : aucun accès numérique, aucune expédition, aucun rendez-vous avant `order.paid` | règle existante de la section 5.5 |
| `0 <= amount_received` ; le paiement passe à `captured` dès que `amount_received >= amount` | `CHECK` et module payment |
| Un excédent reste sur le solde du client chez Stripe, puis il est remboursé ou gardé en avoir sur décision du marchand | back-office (B4) |
| La somme des retenues actives et des rendez-vous d'un créneau ne dépasse jamais sa capacité | verrou sur le créneau, comme pour le stock |

### 12.6 Choix à trancher

- **Jours ouvrés** : calendrier des jours fériés français codé dans CommerceHub, ou simple règle du lundi au vendredi au départ (proposé). **Décidé le 19 décembre 2026** : du lundi au vendredi, sans calendrier des jours fériés au départ.
- **Délais paramétrables** : les 5 jours avant le créneau et les 3 jours ouvrés d'attente, fixes au départ ou réglables par offre de prestation. **Décidé le 19 décembre 2026** : fixes au départ.
- **Excédent** : remboursement automatique, ou décision manuelle du marchand (proposé au départ). **Décidé le 19 décembre 2026** : décision manuelle du marchand.

---

## 13. Tables techniques de N0

Ajoutées avec le paiement Stripe de N0 (issue #9). Elles ne portent pas de donnée métier : elles rendent sûrs deux échanges qui peuvent arriver plusieurs fois, la validation du panier et les webhooks de Stripe. Comme l'outbox (section 4.2), elles ne sont pas comptées dans les 41 tables.

### 13.1 Les tables

```mermaid
erDiagram
    CHECKOUT_REQUEST {
        string idempotency_key PK "en-tête Idempotency-Key, 255 caractères au plus"
        uuid cart_id "réf. cart"
        uuid order_id "réf. order, nullable jusqu'à la création"
        timestamptz created_at
    }
    PROCESSED_WEBHOOK {
        string event_id PK "identifiant de l'événement Stripe, evt_..."
        string type "ex. payment_intent.succeeded"
        timestamptz received_at
    }
```

| Table | Module | Rôle | Niveau |
|---|---|---|---|
| CHECKOUT_REQUEST | order | Une ligne par clé d'idempotence de `POST /store/v1/carts/{id}/complete` (interfaces.md, section 2.3) : la même clé rejoue la commande déjà créée | N0 |
| PROCESSED_WEBHOOK | payment | Un webhook Stripe déjà traité, pour ignorer les livraisons en double (interfaces.md, section 7.1) | N0 |

### 13.2 Règles de gestion et invariants

| Règle | Où elle est vérifiée |
|---|---|
| La clé d'idempotence est réservée avant toute autre écriture ; une requête simultanée avec la même clé attend la fin de la première, puis rejoue sa commande | clé primaire et `INSERT ... ON CONFLICT DO NOTHING` |
| La même clé pour un autre panier est refusée (`IDEMPOTENCY_KEY_REUSED`) | module order |
| La clé, la commande, le panier validé et le paiement `pending` sont écrits dans la même transaction | Unit of Work |
| Un webhook est noté dans la transaction qui le traite : rejoué, même en même temps, il ne change plus rien | clé primaire et `INSERT ... ON CONFLICT DO NOTHING` |
| Le `client_secret` de Stripe n'est jamais stocké : un rejeu le relit chez Stripe | module payment |

Les clés d'idempotence devront être purgées après 24 heures (interfaces.md, section 2.3) ; ce n'est pas encore fait en N0.
