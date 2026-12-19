# CommerceHub - Écrans et parcours utilisateur

> Ce que voient les personnes qui utilisent CommerceHub : les clients sur la vitrine, le marchand dans le back-office.
> Maquettes **basse fidélité** : elles fixent le contenu, les actions et l'enchaînement des écrans, pas le style.
> Document vivant, construit avec la méthode WebTech Forge. Documents liés : feuille-de-route.md, architecture.md, modelisation.md, interfaces.md, design-system.md (couleurs, typographie et composants utilisés par les écrans).

---

## Comment lire ce document

- La **section 1** pose les principes communs à tous les écrans.
- La **section 2** liste les écrans, avec les endpoints qu'ils appellent.
- La **section 3** décrit les parcours qui relient les écrans, en ASCII et en Mermaid.
- Les **sections 4 et 5** donnent une maquette ASCII par écran, avec son contenu, ses actions, ses endpoints et ses états.
- Les **sections 6 à 9** couvrent les états transverses, les URL, l'arrivée des écrans par niveau et les choix encore ouverts.
- La **section 10** montre les moyens de paiement à l'écran : le bloc de paiement de V4, l'attente d'un virement dans V5 et ce qu'en voit le back-office.

Sur le Whiteboard, la page « Écrans » montre les mêmes parcours et les mêmes maquettes. En cas d'écart, **ce document fait foi** et le Whiteboard est mis à jour.

Les exemples (produits, prix, numéros de commande) sont fictifs.

## Sommaire

1. [Principes](#1-principes)
2. [Inventaire des écrans](#2-inventaire-des-écrans)
3. [Parcours utilisateur](#3-parcours-utilisateur)
4. [Maquettes de la vitrine](#4-maquettes-de-la-vitrine)
5. [Maquettes du back-office](#5-maquettes-du-back-office)
6. [États transverses et messages d'erreur](#6-états-transverses-et-messages-derreur)
7. [Navigation et URL](#7-navigation-et-url)
8. [Écrans par niveau](#8-écrans-par-niveau)
9. [Choix à trancher](#9-choix-à-trancher)
10. [Moyens de paiement à l'écran](#10-moyens-de-paiement-à-lécran)

---

## 1. Principes

1. **Le front n'invente rien.** Les prix, les totaux, les remises, les taxes et la disponibilité viennent toujours de l'API. Le front les affiche, il ne les calcule pas.
2. **Le paiement n'est jamais confirmé par le navigateur.** La page de confirmation affiche « paiement en cours de confirmation » tant que le webhook Stripe n'a pas fait passer la commande à `paid`.
3. **Chaque écran prévoit ses états** : chargement, vide, erreur, et les cas métier qui le concernent (rupture de stock, code promo refusé, paiement refusé...).
4. **Mobile d'abord** pour la vitrine : les maquettes sont étroites, une colonne, avec les actions principales toujours visibles.
5. **Une action principale par écran**, mise en avant (par exemple « Ajouter au panier », « Passer commande », « Payer »).
6. **Accessibilité dès le départ, objectif WCAG 2.2 AA et RGAA** : libellés de champs visibles, navigation complète au clavier avec focus visible, contrastes vérifiés dans les deux thèmes, messages d'erreur reliés aux champs et récapitulatif à l'envoi, boutons au nom explicite (« Ajouter T-shirt coton bio au panier »), changements d'état annoncés, affichage correct à 200 % de zoom et à 320px de large. Les règles complètes sont dans la section « Accessibilité » du design system ; les critères par niveau dans feuille-de-route.md, section 6.8.
7. **Le back-office reste fonctionnel avant d'être joli** : listes filtrables, formulaires, actions explicites.
8. **Les écrans s'adaptent au mode de livraison** des variantes (colis, téléchargement, clé de licence, accès en ligne, prestation) et au mode de vente (achat unique ou abonnement) : on ne demande une adresse que s'il y a un colis, on montre un sélecteur de créneau seulement pour une prestation sur rendez-vous, etc. (voir modelisation.md, section 5).

---

## 2. Inventaire des écrans

| Id | Écran | Utilisateur | Rôle | Endpoints appelés | Niveau |
|---|---|---|---|---|---|
| V1 | Liste des produits | Client | Parcourir et filtrer le catalogue | `GET /store/v1/products`, `GET /store/v1/categories` | N0 (simple), N2 |
| V2 | Fiche produit | Client | Choisir une variante et l'ajouter au panier | `GET /store/v1/products/{id_or_slug}`, `POST /store/v1/carts`, `POST .../lines` | N0 (simple), N2 |
| V3 | Panier | Client | Ajuster les quantités, appliquer un code promo | `GET /store/v1/carts/{cart_id}`, `PATCH` et `DELETE .../lines/{line_id}`, `POST .../promotions` | N0 (simple), N2, N5 |
| V4 | Checkout | Client | Saisir coordonnées et livraison, payer | `PATCH /store/v1/carts/{cart_id}`, `POST .../complete`, Stripe.js | N0 (simple), N2 |
| V5 | Confirmation | Client | Voir la commande et son statut de paiement ; accéder aux téléchargements, clés, accès en ligne ou rendez-vous dès le paiement confirmé | `GET /store/v1/orders/{order_id}` | N0 (simple), N2, N6 |
| V6 | Mes accès | Client | Retrouver ses téléchargements, clés de licence et contenus en ligne | `GET /store/v1/customers/me/entitlements`, `GET /store/v1/entitlements/{id}/download` | N6 |
| V7 | Mes rendez-vous | Client | Voir et annuler ses prestations réservées | `GET /store/v1/customers/me/bookings`, `POST /store/v1/bookings/{id}/cancel` | N6 |
| V8 | Mes abonnements | Client | Suivre, mettre en pause, résilier un abonnement, changer de carte | `GET /store/v1/customers/me/subscriptions`, `POST /store/v1/subscriptions/{id}/cancel`, `.../pause`, `.../resume`, `.../payment-method` | N6b |
| V9 | Mes factures et profil fiscal | Client | Télécharger ses factures et avoirs ; indiquer s'il achète comme particulier ou comme entreprise (raison sociale, numéro de TVA, SIREN) | `GET /store/v1/orders/{id}/documents`, `GET /store/v1/documents/{id}/pdf`, `GET/PUT /store/v1/customers/me/tax-profile` | N5 |
| B0 | Connexion admin | Marchand | S'authentifier | Authentification admin (à définir) | N1 |
| B1 | Catalogue | Marchand | Lister, filtrer, créer des produits | `GET /admin/v1/products` | N1 |
| B2 | Édition produit | Marchand | Modifier un produit, ses variantes, ses médias | `GET` et `PATCH /admin/v1/products/{id}`, `POST .../variants`, `POST .../media` | N1 |
| B3 | Commandes | Marchand | Lister et filtrer les commandes | `GET /admin/v1/orders` | N1 (lecture) |
| B4 | Détail commande | Marchand | Expédier, rembourser, annuler | `GET /admin/v1/orders/{id}`, `POST .../fulfillments`, `POST /admin/v1/payments/{id}/refunds`, `POST .../cancel` | N3, N6 |
| B5 | Stock | Marchand | Consulter et ajuster le stock | `GET /admin/v1/stock-levels`, `POST .../{id}/adjustments` | N4 |
| B6 | Rendez-vous | Marchand | Gérer les créneaux et confirmer, terminer ou annuler les prestations | `GET/POST /admin/v1/service-offerings/{id}/slots`, `GET /admin/v1/bookings`, `POST /admin/v1/bookings/{id}/confirm`, `.../complete`, `.../cancel` | N6 |
| B7 | Abonnements | Marchand | Suivre les abonnements, leurs cycles et les impayés | `GET /admin/v1/subscriptions`, `GET /admin/v1/subscriptions/{id}`, `POST .../cancel` | N6b |
| B8 | Conformité | Marchand | Publier une nouvelle version d'un texte juridique, suivre le seuil de TVA de 10 000 € | `GET/POST /admin/v1/legal-texts`, `GET /admin/v1/reports/vat-cross-border` | N5, N6 |
| B9 | Factures et virements | Marchand | Retrouver les factures et avoirs, émettre un avoir, suivre les virements Stripe et leur rapprochement, exporter les faits de vente | `GET /admin/v1/documents`, `POST /admin/v1/documents/{id}/credit-notes`, `GET /admin/v1/payouts`, `GET /admin/v1/payouts/{id}`, `GET /admin/v1/exports/sales-facts` | N5 |

Les comptes clients (inscription, connexion, historique des commandes) arrivent en N2 et seront ajoutés à cet inventaire à ce moment-là.

L'écran B2 (édition produit) gagne en N6 et N6b une partie « Livraison » qui dépend du type de produit : fichier ou contenu en ligne, import de clés de licence, durée et lieu d'une prestation, plans d'abonnement. Le détail commande B4 affiche aussi les accès et rendez-vous créés pour chaque ligne, et, à partir de N5, la facture et les avoirs de la commande (`POST /admin/v1/orders/{id}/invoice` pour une émission manuelle). Le checkout V4 propose en N5 une case « J'achète pour une entreprise » qui ouvre les champs du profil fiscal (voir interfaces.md, section 13).

---

## 3. Parcours utilisateur

### 3.1 Parcours d'achat du client

Schéma ASCII :

```
  [V1 Liste des produits] --Voir--> [V2 Fiche produit] --Ajouter au panier--> [V3 Panier]
                                           |                                      |
                                    rupture de stock :                     Passer commande
                                    bouton désactivé                              |
                                                                                  v
  [V5 Confirmation] <--webhook Stripe-- (Paiement Stripe.js) <--Payer-- [V4 Checkout]
         |                                      |
   statut : en attente,                  paiement refusé :
   puis payée                            retour au checkout avec message
```

Schéma Mermaid :

```mermaid
flowchart LR
    V1["V1 Liste des produits"] -->|Voir| V2["V2 Fiche produit"]
    V2 -->|Ajouter au panier| V3["V3 Panier"]
    V2 -.->|rupture de stock| V2
    V3 -->|Passer commande| V4["V4 Checkout"]
    V3 -->|Continuer mes achats| V1
    V4 -->|Payer| P(["Paiement Stripe.js"])
    P -->|paiement accepté| V5["V5 Confirmation"]
    P -.->|paiement refusé| V4
    V5 -->|Continuer mes achats| V1
```

### 3.2 Parcours du marchand

Schéma ASCII :

```
                    +--> [B1 Catalogue] --Modifier--> [B2 Édition produit]
                    |
  [B0 Connexion] ---+--> [B3 Commandes] --Ouvrir--> [B4 Détail commande] --> expédier,
                    |                                                       rembourser
                    |                                                       ou annuler
                    +--> [B5 Stock] --Ajuster--> (ajustement enregistré)
```

Schéma Mermaid :

```mermaid
flowchart LR
    B0["B0 Connexion admin"] --> B1["B1 Catalogue"]
    B0 --> B3["B3 Commandes"]
    B0 --> B5["B5 Stock"]
    B1 -->|Modifier ou Nouveau produit| B2["B2 Édition produit"]
    B2 -->|Enregistrer| B1
    B3 -->|Ouvrir| B4["B4 Détail commande"]
    B4 -->|Expédier| F(["Expédition créée"])
    B4 -->|Rembourser| R(["Remboursement demandé"])
    B4 -->|Annuler| A(["Commande annulée"])
    B5 -->|Ajuster| J(["Ajustement enregistré"])
```

### 3.3 Après le paiement : ce que reçoit le client selon le type de produit

```mermaid
flowchart LR
    P(["order.paid"]) --> T{"Mode de livraison de la ligne"}
    T -->|shipment| S["Colis préparé puis expédié<br/>suivi sur V5, e-mail d'expédition"]
    T -->|download| D["Lien de téléchargement<br/>sur V5, par e-mail et dans V6"]
    T -->|license_key| K["Clé de licence<br/>sur V5, par e-mail et dans V6"]
    T -->|online_access| O["Accès au contenu en ligne<br/>bouton vers LearnHub, dans V6"]
    T -->|service| B["Rendez-vous demandé ou confirmé<br/>sur V5, par e-mail et dans V7"]
    P -.->|ligne en abonnement| A["Abonnement créé<br/>suivi dans V8, renouvellement automatique"]
```

### 3.4 Parcours de l'abonné

```
  [V2 Fiche produit] --choisir "Abonnement mensuel"--> [V3 Panier] --> [V4 Checkout]
                                                                           |
                                         enregistrement de la carte (Stripe) et accord
                                                                           v
  [V8 Mes abonnements] <------------------------------------------- [V5 Confirmation]
        |        |        |
     pause    reprise   résilier (fin de période)        à chaque période : renouvellement
                                                          automatique, e-mail, accès prolongé
```

---

## 4. Maquettes de la vitrine

### V1 - Liste des produits

```
+------------------------------------------+
| CommerceHub                  Panier (2)  |
+------------------------------------------+
| [ Rechercher un produit       ] [Catég.] |
|                                          |
| +------------------+ +------------------+|
| |     [image]      | |     [image]      ||
| | T-shirt bio      | | Sweat            ||
| | 29,90 €          | | 59,00 €          ||
| | [ Voir ]         | | [ Voir ]         ||
| +------------------+ +------------------+|
| +------------------+ +------------------+|
| |     [image]      | |     [image]      ||
| | Casquette        | | Tote bag         ||
| | 19,00 €          | | 15,00 €          ||
| | [ Voir ]         | | [ Voir ]         ||
| +------------------+ +------------------+|
|              Page suivante >             |
+------------------------------------------+
```

- **Actions** : rechercher, filtrer par catégorie, ouvrir une fiche, page suivante (pagination par curseur).
- **États** : chargement (cartes grisées), aucun résultat (« Aucun produit ne correspond »), erreur réseau (message et bouton « Réessayer »).

### V2 - Fiche produit

```
+------------------------------------------+
| CommerceHub                  Panier (2)  |
+------------------------------------------+
|                 [image]                  |
| T-shirt coton bio                        |
| 29,90 € TTC                              |
|                                          |
| Taille   ( S ) [ M ] ( L )               |
| Couleur  [Bleu] (Blanc)                  |
| En stock : 12                            |
|                                          |
| [ - 1 + ]   [==== Ajouter au panier ====]|
|                                          |
| Description du produit...                |
+------------------------------------------+
```

- **Actions** : choisir les options (qui déterminent la variante), choisir la quantité, ajouter au panier. Le premier ajout crée le panier (`POST /store/v1/carts`).
- **États** : variante en rupture (bouton désactivé, mention « Rupture de stock »), combinaison d'options indisponible, stock insuffisant à l'ajout (`OUT_OF_STOCK`).

### V3 - Panier

```
+------------------------------------------+
| Votre panier                             |
| +--------------------------------------+ |
| | [img] T-shirt bio, M, Bleu  [- 2 +]  | |
| |       29,90 €               Retirer  | |
| +--------------------------------------+ |
| +--------------------------------------+ |
| | [img] Casquette             [- 1 +]  | |
| |       19,00 €               Retirer  | |
| +--------------------------------------+ |
| [ Code promo              ] [Appliquer]  |
| +--------------------------------------+ |
| | Sous-total                  78,80 €  | |
| | Remise                       0,00 €  | |
| | Total TTC                   78,80 €  | |
| +--------------------------------------+ |
| [=========== Passer commande ==========] |
+------------------------------------------+
```

- **Actions** : modifier une quantité, retirer une ligne, appliquer un code promo, passer commande.
- **États** : panier vide (« Votre panier est vide » et lien vers V1), code promo refusé (`PROMOTION_NOT_APPLICABLE`, message sous le champ), stock devenu insuffisant (ligne signalée), panier expiré (`CART_NOT_ACTIVE`).

### V4 - Checkout

```
+------------------------------------------+
|  1 Coordonnées  2 Livraison  (3 Paiement)|
| [ E-mail                              ]  |
| [ Adresse de livraison                ]  |
|                                          |
| Mode de livraison                        |
| ( ) Standard, 3 à 5 jours                |
| ( ) Express, 24 h                        |
|                                          |
| +--------------------------------------+ |
| | Carte bancaire (Stripe Elements)     | |
| +--------------------------------------+ |
| Total TTC                       78,80 €  |
| [============ Payer 78,80 € ===========] |
+------------------------------------------+
```

- **Actions** : enregistrer e-mail et adresses (`PATCH` du panier), valider (`POST .../complete` avec une clé d'idempotence), payer avec Stripe Elements.
- **États** : champ invalide (`VALIDATION_ERROR`, message sous le champ), paiement refusé (message de Stripe, on reste sur l'écran), panier expiré ou déjà validé (`CART_NOT_ACTIVE`), double clic sur « Payer » (sans effet grâce à l'idempotence).

### V5 - Confirmation

```
+------------------------------------------+
| Merci pour votre commande                |
| Commande CH-000123                       |
| +--------------------------------------+ |
| | Paiement en cours de confirmation    | |
| +--------------------------------------+ |
| Un e-mail de confirmation vous sera      |
| envoyé.                                  |
| +--------------------------------------+ |
| | T-shirt bio x2              59,80 €  | |
| | Casquette x1                19,00 €  | |
| | Total                       78,80 €  | |
| +--------------------------------------+ |
| [ Continuer mes achats ]                 |
+------------------------------------------+
```

- **Actions** : continuer les achats.
- **États** : en attente de confirmation (la page interroge `GET /store/v1/orders/{order_id}` toutes les quelques secondes, pendant une durée limitée), payée, paiement échoué (lien pour réessayer).

### V2 - Variantes de la fiche produit selon le type

```
 Produit numérique (download)          Prestation sur rendez-vous (service)
+------------------------------+      +------------------------------+
| Guide e-commerce (PDF)       |      | Atelier conseil, 1 h         |
| 19,00 € TTC                  |      | 90,00 € TTC                  |
| Format  [PDF] (EPUB)         |      | À distance (visioconférence) |
| Téléchargement immédiat      |      | Créneau                      |
| après paiement               |      | ( mar. 10:00 ) [ mer. 14:00 ]|
|                              |      | ( jeu. 09:00 )               |
| [===== Ajouter au panier ===]|      | [==== Réserver et payer ====]|
+------------------------------+      +------------------------------+

 Accès en ligne (online_access)        Abonnement (selling plan)
+------------------------------+      +------------------------------+
| Cours Python (LearnHub)      |      | Box café                     |
| 149,00 € TTC                 |      | ( ) Achat unique   24,00 €   |
| Accès 12 mois au cours       |      | (o) Abonnement     21,00 €   |
| 24 leçons, quiz, certificat  |      |     Fréquence [ Mensuelle v ]|
|                              |      | Sans engagement, résiliable  |
|                              |      | à tout moment                |
| [===== Ajouter au panier ===]|      | [===== S'abonner ===========]|
+------------------------------+      +------------------------------+
```

- Pour une clé de licence, la fiche indique « Clé livrée par e-mail après paiement » et passe en « Indisponible » quand il n'y a plus de clés.
- **États** : créneau complet entre-temps (`SLOT_UNAVAILABLE`), plus de clés (`LICENSE_KEYS_EXHAUSTED`).

### V4 - Checkout d'un panier sans colis

```
+------------------------------------------+
|  1 Coordonnées  (2 Paiement)             |
| [ E-mail                              ]  |
| [ Pays de facturation v               ]  |
|                                          |
| Aucune livraison : produits numériques   |
| et prestations.                          |
|                                          |
| Quand voulez-vous accéder au contenu ?   |
| (o) Tout de suite                        |
|     [ ] Je demande l'accès immédiat et   |
|         je reconnais perdre mon droit    |
|         de rétractation (texte v1)       |
| ( ) Dans 14 jours, à la fin du délai de  |
|     rétractation                         |
|                                          |
| +--------------------------------------+ |
| | Carte bancaire (Stripe Elements)     | |
| +--------------------------------------+ |
| [============ Payer 19,00 € ===========] |
+------------------------------------------+
```

- Le choix n'apparaît que si le panier contient du numérique ou une prestation. La case n'est jamais pré-cochée ; « Tout de suite » sans la case cochée renvoie `WITHDRAWAL_CONSENT_REQUIRED`.
- Le texte de la case vient de `GET /store/v1/legal-texts` et sa version est envoyée avec la validation ; si le texte a changé entre-temps (`LEGAL_TEXT_OUTDATED`), il est réaffiché. Libellé exact **à faire valider** juridiquement.
- Pour une prestation, le même choix s'applique : sans accord, le premier créneau proposé tombe après la fin du délai de rétractation.
- L'e-mail de confirmation reprend le choix et l'accord donnés.
- Pour un abonnement, l'écran rappelle le montant, la fréquence, la date du prochain prélèvement et les conditions de résiliation avant le bouton « S'abonner ».

### V5 - Confirmation d'une commande numérique ou de prestation

```
+------------------------------------------+
| Merci pour votre commande                |
| Commande CH-000124            [ Payée ]  |
| +--------------------------------------+ |
| | Guide e-commerce (PDF)               | |
| | [ Télécharger ]  3 téléchargements   | |
| +--------------------------------------+ |
| | Licence logiciel                     | |
| | XXXX-XXXX-XXXX-7F2A     [ Copier ]   | |
| +--------------------------------------+ |
| | Cours Python                         | |
| | [ Accéder au cours sur LearnHub ]    | |
| +--------------------------------------+ |
| | Atelier conseil, mer. 14:00          | |
| | Rendez-vous confirmé                 | |
| +--------------------------------------+ |
| Retrouvez tout dans « Mes accès ».       |
+------------------------------------------+
```

- **États** : tant que le paiement n'est pas confirmé par le webhook, les accès affichent « Disponible dès la confirmation du paiement ».

### V6 - Mes accès

```
+------------------------------------------+
| Mon compte > Mes accès                   |
| [Tous]  Téléchargements  Licences  Cours |
|                                          |
| Guide e-commerce (PDF)                   |
|   [ Télécharger ]   2 restants           |
| Licence logiciel                         |
|   XXXX-XXXX-XXXX-7F2A        [ Copier ]  |
| Cours Python                             |
|   [ Accéder ]   jusqu'au 19/12/2027      |
| Ancien guide (expiré)                    |
|   Accès expiré                           |
+------------------------------------------+
```

- **États** : aucun accès, accès différé (« Disponible le JJ/MM », statut `pending`), limite de téléchargements atteinte (`DOWNLOAD_LIMIT_REACHED`), accès expiré ou révoqué (`ENTITLEMENT_NOT_ACTIVE`).

### V7 - Mes rendez-vous

```
+------------------------------------------+
| Mon compte > Mes rendez-vous             |
|                                          |
| À venir                                  |
| Atelier conseil   mer. 14:00   Confirmé  |
|                         [ Annuler ]      |
| Installation      à planifier  Demandé   |
|                                          |
| Passés                                   |
| Atelier conseil   12/11        Réalisé   |
+------------------------------------------+
```

- **États** : annulation hors délai (`BOOKING_NOT_CANCELABLE`), aucun rendez-vous.

### V8 - Mes abonnements

```
+------------------------------------------+
| Mon compte > Mes abonnements             |
| +--------------------------------------+ |
| | Box café, mensuel           Actif    | |
| | 21,00 € / mois                       | |
| | Prochain prélèvement : 19/01         | |
| | [Mettre en pause] [Changer de carte] | |
| | [ Résilier ]                         | |
| +--------------------------------------+ |
| +--------------------------------------+ |
| | Cours Python, annuel    Paiement     | |
| |                         en échec     | |
| | [ Mettre à jour ma carte ]           | |
| +--------------------------------------+ |
+------------------------------------------+
```

- **États** : paiement en échec (`past_due`, invitation à changer de carte), résiliation programmée (« Actif jusqu'au... »), action impossible (`SUBSCRIPTION_NOT_ACTIVE`).

### V9 - Mes factures et profil fiscal

```
+------------------------------------------+
| Mon compte > Mes factures                |
| FA-2027-000042   15/01/2027   168,00 €   |
|   Commande CH-000123   [ Télécharger ]   |
| AV-2027-000003   20/01/2027   -16,20 €   |
|   Avoir sur FA-2027-000042 [Télécharger] |
|                                          |
| Profil fiscal                            |
| (o) Particulier   ( ) Entreprise         |
| Raison sociale [                     ]   |
| N° de TVA      [                     ]   |
| SIREN          [                     ]   |
| [ Enregistrer ]                          |
+------------------------------------------+
```

- Les factures et avoirs sont en lecture seule : un document émis ne change jamais. Modifier le profil fiscal ne touche pas les factures déjà émises.
- **États** : aucune facture (« Vos factures apparaîtront ici après votre premier achat »), numéro de TVA refusé (`INVALID_VAT_NUMBER`), contrôle du numéro en cours.

---

## 5. Maquettes du back-office

### B1 - Catalogue

```
+------------------------------------------+
| [Catalogue]  Commandes   Stock           |
| [ Rechercher            ] [ Statut v ]   |
| [========== Nouveau produit ==========]  |
|                                          |
| Produit        Statut      Action        |
| T-shirt bio    Publié      [Modifier]    |
| Sweat          Brouillon   [Modifier]    |
| Casquette      Publié      [Modifier]    |
| Tote bag       Archivé     [Modifier]    |
|                                          |
|              Page suivante >             |
+------------------------------------------+
```

- **Actions** : rechercher, filtrer par statut, créer un produit, ouvrir un produit.
- **États** : catalogue vide (invitation à créer le premier produit), filtre sans résultat.

### B2 - Édition produit

```
+------------------------------------------+
| [ Titre : T-shirt coton bio           ]  |
| [ Slug               ] [ Statut v     ]  |
| [ Description                         ]  |
| [                                     ]  |
| Catégories : Hauts, Bio                  |
|                                          |
| Variantes                                |
| SKU         Options      Prix            |
| TSB-M-BL    M, Bleu      29,90 €         |
| TSB-L-BL    L, Bleu      29,90 €         |
|                                          |
| [img] [img] [ + Média ]                  |
| [====== Enregistrer ======]  [Publier]   |
+------------------------------------------+
```

- **Actions** : modifier les champs, gérer les variantes et leurs prix, téléverser des médias (vers R2), enregistrer, publier.
- **États** : SKU en double (erreur sur la ligne), modification concurrente (`412 PRECONDITION_FAILED` : « Ce produit a été modifié entre-temps, rechargez-le »), téléversement en cours ou échoué.

### B3 - Commandes

```
+------------------------------------------+
|  Catalogue  [Commandes]  Stock           |
|  [Toutes]  À expédier  Remboursées       |
|                                          |
| Numéro      Statut        Total          |
| CH-000123   Payée         78,80 €        |
| CH-000122   Expédiée      24,00 €        |
| CH-000121   En attente    89,90 €        |
| CH-000120   Annulée       15,00 €        |
|                                          |
| [ Ouvrir CH-000123 ]                     |
+------------------------------------------+
```

- **Actions** : filtrer par statut, ouvrir une commande.
- **États** : aucune commande, filtre sans résultat.

### B4 - Détail commande

```
+------------------------------------------+
| CH-000123                      [ Payée ] |
| +--------------------------------------+ |
| | T-shirt bio, M x2           59,80 €  | |
| | Casquette x1                19,00 €  | |
| | Total                       78,80 €  | |
| +--------------------------------------+ |
| +----------------+ +-------------------+ |
| | Client         | | Paiement          | |
| | nom, adresse   | | Capturé : 78,80 € | |
| +----------------+ +-------------------+ |
| [== Expédier ==] [Rembourser] [Annuler]  |
|                                          |
| Historique                               |
| - Commande passée                        |
| - Paiement confirmé                      |
+------------------------------------------+
```

- **Actions** : expédier (N6), rembourser tout ou partie (N3), annuler (N3). Les boutons disponibles dépendent du statut (machine à états).
- **États** : transition interdite (`INVALID_TRANSITION`, bouton masqué ou désactivé), remboursement supérieur au capturé (`REFUND_EXCEEDS_CAPTURED`), remboursement en cours chez Stripe (`202`, statut mis à jour à la réception du webhook).

### B5 - Stock

```
+------------------------------------------+
|  Catalogue   Commandes  [Stock]          |
| [ Entrepôt : Paris     ] [ Stock bas ]   |
|                                          |
| SKU        Phys.  Rés.  Dispo            |
| TSB-M-BL   12     2     10               |
| TSB-L-BL   3      1     2                |
| SWT-M-NO   20     0     20               |
| CAS-U-GR   0      0     0                |
|                                          |
| +--------------------------------------+ |
| | Ajuster TSB-L-BL                     | |
| | [ Quantité : -1 ] [ Motif : casse ]  | |
| | [====== Enregistrer l'ajustement ===]| |
| +--------------------------------------+ |
+------------------------------------------+
```

- **Actions** : choisir l'entrepôt, filtrer les stocks bas, enregistrer un ajustement (quantité positive ou négative et motif).
- **États** : stock bas (ligne signalée), ajustement qui rendrait le stock négatif (refusé, message), aucune variante en stock.

### B2 - Partie « Livraison » de l'édition produit (N6, N6b)

```
+------------------------------------------+
| Type du produit  ( ) Physique            |
|                  (o) Numérique           |
|                  ( ) Service             |
| Variante PDF : mode [ Téléchargement v ] |
|   [ Fichier : guide.pdf ] [Remplacer]    |
|   Téléchargements max [ 5 ]              |
| Variante Licence : mode [ Clé v ]        |
|   Clés disponibles : 42  [Importer CSV]  |
| Variante Cours : mode [ Accès en ligne v]|
|   Fournisseur [ LearnHub v ]             |
|   Cours [ Python, niveau 1 v ] 365 jours |
|                                          |
| Plans d'abonnement                       |
|   Mensuel  21,00 €   essai 0 j   [Modif.]|
|   [ + Ajouter un plan ]                  |
+------------------------------------------+
```

- Pour un service : durée, lieu (à distance, sur place, chez le client), délai minimal et rendez-vous obligatoire ou non.

### B6 - Rendez-vous

```
+------------------------------------------+
|  Catalogue  Commandes  Stock [Rendez-vous]|
| Prestation [ Atelier conseil v ]         |
|                                          |
| Créneaux de la semaine                   |
| mar. 10:00   1/1 réservé                 |
| mer. 14:00   1/1 réservé                 |
| jeu. 09:00   0/1          [ + Créneau ]  |
|                                          |
| Demandes à traiter                       |
| Installation, client B   [ Confirmer ]   |
| Atelier, client A, mer.  [ Terminé ]     |
|                          [ Absent ]      |
+------------------------------------------+
```

- **États** : créneau complet, chevauchement de créneaux, annulation à rembourser.

### B7 - Abonnements

```
+------------------------------------------+
|  ...  Rendez-vous  [Abonnements]         |
|  [Tous]  Actifs  En échec  Résiliés      |
|                                          |
| Client      Plan            Statut       |
| client A    Box, mensuel    Actif        |
| client B    Cours, annuel   En échec     |
| client C    Box, mensuel    Résilié      |
|                                          |
| Détail client B                          |
| Cycles : 19/11 payé, 19/12 en échec      |
| [ Résilier ]                             |
+------------------------------------------+
```

- **États** : relances de paiement en cours, résiliation en fin de période.

### B8 - Conformité

```
+------------------------------------------+
|  ...  Abonnements  [Conformité]          |
| Textes juridiques                        |
| Renonciation (numérique)   v2   en ligne |
| Renonciation (prestation)  v1   en ligne |
| Conditions d'abonnement    v1   en ligne |
| [ + Nouvelle version ]                   |
|                                          |
| Seuil de TVA, ventes UE hors France      |
| 2025 : 3 200 € HT                        |
| 2026 : 7 850 € HT  [=======    ] 79 %    |
|        sur 10 000 €                      |
+------------------------------------------+
```

- Une version publiée n'est jamais modifiée : on en crée une nouvelle, ce qui garde la preuve de ce que chaque client a accepté.
- **États** : seuil approché (alerte à 80 %), seuil dépassé (TVA du pays de l'acheteur à appliquer, à confirmer avec l'expert-comptable).

### B9 - Factures et virements

```
+------------------------------------------+
|  ...  Conformité  [Factures et virements]|
| Documents          [Factures v] [Janv v] |
| FA-2027-000042  CH-000123  168,00 €      |
|                         [ Émettre avoir ]|
| AV-2027-000003  avoir      -16,20 €      |
|                                          |
| Virements Stripe                         |
| 18/01  412,35 €  rapproché          OK   |
| 25/01  198,10 €  écart 2,40 €    A voir  |
|                                          |
| [ Exporter les faits de vente (CSV) ]    |
+------------------------------------------+
```

- Pas de bouton « Modifier » sur un document émis : une correction passe toujours par un avoir.
- L'export reprend une ligne par ligne de document, avec nature de revenu, pays, régime, taux et montants ; le choix des comptes reste au logiciel comptable.
- **États** : avoir supérieur au reste de la facture (`CREDIT_NOTE_EXCEEDS_INVOICE`), virement non rapproché (`PAYOUT_NOT_RECONCILED`), aucun virement sur la période.

---

## 6. États transverses et messages d'erreur

### 6.1 États communs

| État | Comportement |
|---|---|
| Chargement | Squelettes grisés à la place du contenu, pas d'écran blanc |
| Vide | Message explicite et action pour en sortir (par exemple « Créer un produit ») |
| Erreur réseau ou `5xx` | Message « Un problème est survenu » et bouton « Réessayer » |
| Session expirée (`401`) | Retour à la connexion, puis retour à l'écran d'origine |
| Droits insuffisants (`403`) | Message « Vous n'avez pas accès à cette action » |

### 6.2 Codes d'erreur de l'API et messages affichés

| Code API | Écrans concernés | Message proposé |
|---|---|---|
| `VALIDATION_ERROR` | V4, B2 | Message sous chaque champ concerné |
| `OUT_OF_STOCK` | V2, V3 | « Il ne reste que N exemplaires de ce produit. » |
| `VARIANT_NOT_SELLABLE` | V2, V3 | « Ce produit n'est plus disponible. » |
| `PROMOTION_NOT_APPLICABLE` | V3 | « Ce code promo n'est pas valable pour ce panier. » |
| `CART_NOT_ACTIVE` | V3, V4 | « Votre panier a expiré ou a déjà été validé. » |
| `RESERVATION_EXPIRED` | V4 | « Votre réservation a expiré, vérifiez votre panier. » |
| `PRECONDITION_FAILED` | B2 | « Ce produit a été modifié entre-temps, rechargez-le. » |
| `INVALID_TRANSITION` | B4 | « Cette action n'est pas possible pour une commande dans cet état. » |
| `REFUND_EXCEEDS_CAPTURED` | B4 | « Le montant dépasse ce qui a été encaissé. » |
| `PAYMENT_PROVIDER_UNAVAILABLE` | V4, B4 | « Le service de paiement est momentanément indisponible. » |
| `WITHDRAWAL_CONSENT_REQUIRED` | V4 | « Cochez la case pour accéder immédiatement à vos contenus. » |
| `LICENSE_KEYS_EXHAUSTED` | V2, V3 | « Ce produit est momentanément indisponible. » |
| `SLOT_UNAVAILABLE` | V2, V3, V4 | « Ce créneau n'est plus disponible, choisissez-en un autre. » |
| `DOWNLOAD_LIMIT_REACHED` | V6 | « Vous avez atteint le nombre maximal de téléchargements. Contactez-nous si besoin. » |
| `ENTITLEMENT_NOT_ACTIVE` | V6 | « Cet accès a expiré. » |
| `BOOKING_NOT_CANCELABLE` | V7 | « Ce rendez-vous ne peut plus être annulé en ligne. » |
| `SUBSCRIPTION_NOT_ACTIVE` | V8, B7 | « Cette action n'est pas possible pour cet abonnement. » |
| `LEGAL_TEXT_OUTDATED` | V4 | « Les conditions ont été mises à jour, merci de les relire. » |
| `ORDER_NOT_INVOICEABLE` | B4 | « Cette commande ne peut pas encore être facturée (non payée ou annulée). » |
| `DOCUMENT_ALREADY_ISSUED` | B4 | « La facture de cette commande a déjà été émise. » |
| `CREDIT_NOTE_EXCEEDS_INVOICE` | B9 | « Le montant de l'avoir dépasse ce qui reste sur la facture. » |
| `INVALID_VAT_NUMBER` | V4, V9 | « Ce numéro de TVA n'est pas valide. Vérifiez-le ou laissez le champ vide. » |
| `PAYOUT_NOT_RECONCILED` | B9 | « Ce virement ne correspond pas aux opérations attendues : écart à vérifier. » |

---

## 7. Navigation et URL

| Écran | URL vitrine ou back-office |
|---|---|
| V1 Liste des produits | `/` et `/produits?categorie=...` |
| V2 Fiche produit | `/produits/[slug]` |
| V3 Panier | `/panier` |
| V4 Checkout | `/checkout` |
| V5 Confirmation | `/commande/[id]` |
| B0 Connexion admin | `/admin/connexion` |
| B1 Catalogue | `/admin/catalogue` |
| B2 Édition produit | `/admin/catalogue/[id]` |
| B3 Commandes | `/admin/commandes?statut=...` |
| B4 Détail commande | `/admin/commandes/[id]` |
| B5 Stock | `/admin/stock?entrepot=...` |
| V6 Mes accès | `/compte/acces` |
| V7 Mes rendez-vous | `/compte/rendez-vous` |
| V8 Mes abonnements | `/compte/abonnements` |
| V9 Mes factures et profil fiscal | `/compte/factures` |
| B6 Rendez-vous | `/admin/rendez-vous?prestation=...` |
| B7 Abonnements | `/admin/abonnements?statut=...` |
| B8 Conformité | `/admin/conformite` |
| B9 Factures et virements | `/admin/factures?type=...&mois=...` et `/admin/virements` |

Les filtres sont dans l'URL, pour qu'un écran filtré puisse être partagé ou rechargé à l'identique.

---

## 8. Écrans par niveau

| Niveau | Écrans |
|---|---|
| N0 | V1, V2, V3, V4, V5 en version rudimentaire : juste de quoi acheter un produit de bout en bout |
| N1 | B0, B1, B2, B3 (lecture des commandes) |
| N2 | Vitrine complète : filtres, quantités, adresses, comptes clients, suivi de commande |
| N3 | B4 : remboursement, annulation ; statut de paiement fiable sur V5 |
| N4 | B5, affichage de la disponibilité sur V2 et V3 |
| N5 | Code promo sur V3, détail des remises et taxes ; préparation comptable : V9, B9, facture et avoirs sur B4, profil fiscal au checkout V4 |
| N6 | Expédition et retours sur B4 ; produits numériques et prestations : variantes de V2, checkout sans colis, accès sur V5, V6, V7, partie « Livraison » de B2, B6 |
| N6b | Abonnements : choix du plan sur V2, conditions sur V4, V8, plans d'abonnement dans B2, B7 |
| N5, N6 | Conformité : suivi du seuil de TVA (N5), textes juridiques versionnés et choix accès immédiat ou différé (N6), B8 |
| N7 | Sélecteur de canal ou de devise sur la vitrine, filtre par canal dans le back-office |
| N8 | Écrans de gestion des apps et des webhooks dans le back-office |

---

## 9. Choix à trancher

- **Framework du back-office** : Next.js comme la vitrine, ou un outil d'administration générique (par exemple React Admin) branché sur l'API admin.
- **Bibliothèque de composants** pour la vitrine et le back-office.
- **Maquettes haute fidélité** : à faire en N2, quand la vitrine prend forme, à partir de ces maquettes basse fidélité.
- **Checkout** : une page avec étapes (proposé) ou plusieurs pages.
- **Suivi de commande sans compte** : lien signé envoyé par e-mail (proposé) ou numéro de commande et e-mail.
- **Langues** : français seul au départ, ou internationalisation prévue dès N2.
- **Prestations** : choix du créneau directement sur la fiche (proposé pour les rendez-vous simples) ou demande puis confirmation par le marchand.
- **Accès LearnHub** : ouverture dans un nouvel onglet avec connexion automatique (lien signé) ou connexion séparée sur LearnHub.
- **Libellés juridiques** (renonciation au droit de rétractation, conditions d'abonnement) : à faire valider avant la mise en production.

---

## 10. Moyens de paiement à l'écran

Décision du 19 décembre 2026 (modelisation.md, section 12) : carte bancaire, Apple Pay, Google Pay et PayPal pour tous les produits ; virement bancaire pour les paniers qui contiennent une prestation. Ces règles s'appliquent à V4, V5, B4 et B6. Les maquettes haute fidélité sont dans Claude Design (design-system.md, section 15).

### 10.1 Le paiement dans V4

```
+------------------------------------------+
| Paiement express                         |
| [ Apple Pay ]  [ Google Pay ]            |
| --------------- ou ---------------       |
| Paiement                                 |
| ( Carte ) ( PayPal ) ( Virement )        |
| +--------------------------------------+ |
| | Numéro de carte                      | |
| | [ 1234 1234 1234 1234            ]   | |
| | Expiration [ MM / AA ]  CVC [ 123 ]  | |
| +--------------------------------------+ |
+------------------------------------------+
```

- **Tout ce bloc est le Payment Element de Stripe**, sauf le titre. CommerceHub ne dessine pas les champs et ne voit jamais les numéros de carte. Son apparence reprend les tokens du design system (couleurs, police, rayons), en clair comme en sombre.
- **Paiement express** : les boutons Apple Pay et Google Pay n'apparaissent que sur un appareil qui les accepte. Sans eux, la ligne « ou » disparaît aussi.
- **Onglets** : seuls les moyens autorisés pour ce panier apparaissent.

| Moyen | Affiché quand | Ce que voit le client |
|---|---|---|
| Carte | Toujours | Champs de carte ; vérification 3-D Secure de sa banque si elle la demande |
| Apple Pay, Google Pay | L'appareil les accepte | Bouton en haut de la section, puis la fenêtre de l'appareil |
| PayPal | Toujours | Bouton qui ouvre PayPal, puis retour sur la boutique |
| Virement | Le panier contient une prestation, sans abonnement, et le créneau commence dans 5 jours ou plus | Texte : « Vous recevrez nos coordonnées bancaires. Votre créneau est retenu 3 jours ouvrés, jusqu'au mercredi 23 décembre. Le guide et la formation s'ouvriront à l'arrivée du virement. » |
| Virement indisponible | Le panier contient une prestation mais le créneau est trop proche | Onglet absent, et une phrase sous les onglets : « Virement possible pour un créneau à partir du lundi 4 janvier. » |

- Le bouton du résumé suit le moyen choisi : « Payer 259,00 € » pour la carte et PayPal, « Commander et recevoir les coordonnées bancaires » pour le virement.

### 10.2 V5 - En attente de virement

```
+------------------------------------------+
| Commande enregistrée                     |
| Commande CH-000125   [ En attente du     |
|                        virement ]        |
| Votre créneau est retenu jusqu'au        |
| mercredi 23 décembre. Faites le virement |
| avant cette date.                        |
| +--------------------------------------+ |
| | Montant      259,00 €      [ Copier ] | |
| | IBAN         FR76 ....     [ Copier ] | |
| | BIC          ........      [ Copier ] | |
| | Titulaire    WebTech Solutions        | |
| | Référence    CH-000125     [ Copier ] | |
| +--------------------------------------+ |
| Indiquez bien la référence : elle relie  |
| votre virement à la commande.            |
| Vos accès                                |
|   Guide, Formation : disponibles à       |
|   l'arrivée du virement                  |
|   Atelier, lun. 4 janv. 10:00 : retenu   |
+------------------------------------------+
```

- **États** :
  - virement partiel reçu : « Nous avons reçu 200,00 €. Il reste 59,00 € à virer avant le mercredi 23 décembre. » ;
  - date limite dépassée : « Le délai est dépassé : la commande est annulée et le créneau libéré. Si vous avez fait le virement, il vous sera remboursé. » ;
  - virement reçu : l'écran devient la confirmation habituelle (V5).
- **E-mails** : coordonnées du virement dès la commande, rappel la veille de la date limite, puis confirmation ou annulation.
- Les coordonnées s'affichent en police à chasse fixe. Chaque bouton « Copier » a un nom accessible complet (« Copier l'IBAN ») et annonce « Copié » dans une zone `aria-live`.

### 10.3 Back-office

- **B4 Détail commande** : moyen de paiement (avec le portefeuille éventuel), statut, montant reçu, date limite. Actions : repousser la date limite, traiter un excédent (rembourser ou garder en avoir).
- **B6 Rendez-vous** : un créneau retenu par un virement attendu s'affiche « Retenu, virement attendu jusqu'au ... », à part des rendez-vous confirmés.
- **Liste des virements attendus** : filtre de B3 Commandes (`payment.method = bank_transfer`, `awaiting_transfer`), trié par date limite.

### 10.4 Statuts affichés (StatusBadge)

| Fait métier | Libellé | Ton |
|---|---|---|
| Paiement `awaiting_transfer` | En attente du virement | warning |
| Virement partiel | Virement incomplet | warning |
| Retenue de créneau active | Créneau retenu | info |
| Paiement expiré | Délai dépassé | danger |

Ces quatre statuts ne sont pas encore des clés du `StatusBadge`. En attendant de les ajouter au design system (clés `awaiting_transfer`, `transfer_partial`, `slot_held`, `payment_expired`), les maquettes utilisent `tone` avec un libellé libre.

### 10.5 Par niveau

| Niveau | Arrivée |
|---|---|
| N0 | Carte bancaire dans le Payment Element |
| N3 | Apple Pay, Google Pay et PayPal ; moyen et portefeuille affichés dans B4 |
| N6 | Virement pour les prestations : onglet conditionnel, V5 en attente de virement, e-mails, B4 et B6 complétés |
| N6b | Abonnement payable par carte, portefeuille ou PayPal ; jamais par virement |
