# CommerceHub - Design system

> L'identité visuelle et les composants communs à la vitrine et au back-office de CommerceHub : couleurs, typographie, espacements, composants, accessibilité et intégration dans Next.js et Tailwind.
> Document vivant, construit avec la méthode WebTech Forge. Design system en ligne : [CommerceHub (design system)](https://claude.ai/artifact/8k9w8UrCCcYXp7oq99HNpa).
> Documents liés : feuille-de-route.md, architecture.md, modelisation.md, interfaces.md, ecrans.md.
> Maquettes des écrans : [CommerceHub - Parcours d'achat](https://claude.ai/artifact/XsdPbUUihDEeLy86pS7oVK) (Claude Design, section 15).

---

## Comment lire ce document

- Les **sections 1 à 3** posent l'identité : ce que contient le design system, ses principes et son ton.
- Les **sections 4 à 8** décrivent les fondations : couleurs, typographie, espacements et rayons, états et interaction, icônes.
- La **section 9** présente les sept composants, leurs props et les écrans qui les utilisent.
- La **section 10** fixe les règles d'accessibilité (objectif WCAG 2.2 AA, vérifié avec le RGAA).
- Les **sections 11 à 14** couvrent l'intégration dans Next.js et Tailwind, l'arrivée des éléments par niveau, la façon de faire évoluer le système et les choix encore ouverts.
- La **section 15** présente les maquettes des écrans faites dans Claude Design avec ce design system : le parcours d'achat V1 à V5, en bureau et en mobile, en thème clair et en thème sombre.

**Règle de vérité** : les valeurs font foi dans le design system en ligne (`project/tokens.json` et les composants de `project/components/`). Ce document en est la version lisible : toute modification du design system le met à jour en même temps, et inversement.

## Sommaire

1. [Vue d'ensemble](#1-vue-densemble)
2. [Principes](#2-principes)
3. [Ton et rédaction](#3-ton-et-rédaction)
4. [Couleurs](#4-couleurs)
5. [Typographie](#5-typographie)
6. [Espacements, rayons, ombres et mise en page](#6-espacements-rayons-ombres-et-mise-en-page)
7. [États et interaction](#7-états-et-interaction)
8. [Iconographie](#8-iconographie)
9. [Composants](#9-composants)
10. [Accessibilité](#10-accessibilité)
11. [Intégration dans Next.js et Tailwind](#11-intégration-dans-nextjs-et-tailwind)
12. [Arrivée par niveau](#12-arrivée-par-niveau)
13. [Faire évoluer le design system](#13-faire-évoluer-le-design-system)
14. [Choix à trancher](#14-choix-à-trancher)
15. [Maquettes des écrans](#15-maquettes-des-écrans)

---

## 1. Vue d'ensemble

CommerceHub est un moteur e-commerce headless. Son design system sert deux surfaces : la **vitrine**, où le client achète, et le **back-office**, où le marchand gère le catalogue, les commandes, le stock et les factures. Les deux partagent les mêmes tokens ; la vitrine respire davantage, le back-office est plus dense.

| Choix | Décision |
|---|---|
| Identité | Nouvelle, propre à CommerceHub (aucune charte existante reprise) |
| Personnalité | Sobre et professionnelle : neutres chauds, une seule couleur d'accent (pétrole) |
| Thèmes | Clair et sombre dès le départ |
| Cible technique | Next.js et Tailwind ; tokens exposés en variables CSS |
| Accessibilité | WCAG 2.2 niveau AA, vérifié avec le RGAA avant toute vente réelle |

Le design system contient :

| Élément | Contenu |
|---|---|
| Tokens | 18 couleurs en deux thèmes, 8 styles de texte sur 2 familles, 7 espacements, 4 rayons, 1 ombre |
| Brand book | Principes, ton, règles d'usage de chaque token, statuts métier, accessibilité, intégration Tailwind |
| Composants | 7 composants React 18 de référence : `Button`, `TextField`, `ErrorSummary`, `StatusBadge`, `Price`, `ProductCard`, `DataTable` |
| Couverture | La palette et un motif de tuiles (grille de produits, ligne de tableau) |

Ce qu'il ne contient pas encore : logo, jeu d'icônes propre, illustrations. Les maquettes d'écrans haute fidélité existent à part, dans Claude Design (section 15).

---

## 2. Principes

1. **Le contenu d'abord.** Le produit, le prix et l'état de la commande sont les vedettes. La couleur d'accent est rare : elle désigne l'action principale et ce qui est sélectionné.
2. **Un état se lit en mots.** Chaque statut (payée, en attente, en rupture...) porte toujours un libellé. La couleur le renforce, elle ne le remplace jamais.
3. **Des filets plutôt que des ombres.** Les cartes et les tableaux sont délimités par `border` ; `shadow-overlay` est réservé à ce qui flotte (menus, dialogues).
4. **Les chiffres sont exacts et alignés.** Prix, quantités et totaux en chiffres tabulaires, alignés à droite dans les tableaux.

---

## 3. Ton et rédaction

- Vouvoiement, phrases courtes, sans point d'exclamation ni emoji.
- Casse de phrase partout : « Ajouter au panier », jamais « Ajouter Au Panier ».
- Un bouton commence par un verbe et dit ce qui va se passer : « Payer 168,00 € », « Émettre un avoir », « Exporter les faits de vente (CSV) ».
- Les messages d'erreur disent ce qui s'est passé et quoi faire : « Il ne reste que 2 exemplaires de ce produit. » plutôt que « Erreur de stock ».
- Formats français : prix `19,00 €` (espace insécable avant €), dates `15/01/2027`, heures `14 h 30`.
- Identifiants (numéro de commande `CH-000123`, facture `FA-2027-000042`, SKU) en style `mono`, recopiés tels quels.

---

## 4. Couleurs

### 4.1 Les tokens

Le premier thème (clair) sert de valeur par défaut. `focus-ring` est un alias de `accent` dans les deux thèmes.

| Token | Clair | Sombre | Usage |
|---|---|---|---|
| `surface-50` | `#faf8f5` | `#161412` | Fond de page de la vitrine et du back-office. |
| `surface-100` | `#ffffff` | `#1f1c19` | Cartes, panneaux, champs de saisie, lignes de tableau. |
| `surface-200` | `#f2eee8` | `#2a2622` | Fond discret : en-tête de tableau, survol d'une ligne, zone de filtres, bouton secondaire. |
| `border` | `#e3ddd4` | `#3a352f` | Filets de séparation : contour des cartes, lignes de tableau. Décoratif, jamais seul pour signaler un état. |
| `border-strong` | `#8a8277` | `#7d756b` | Contour des contrôles (champ, case, sélecteur) : au moins 3:1 sur surface-50, surface-100 et surface-200 dans les deux thèmes. |
| `ink` | `#221e1a` | `#f3eee7` | Texte principal, titres et prix, sur surface-50, surface-100 et surface-200. |
| `ink-muted` | `#5f584f` | `#b3aba0` | Texte secondaire : métadonnées, aide sous un champ, SKU, dates. Lisible (4.5:1) sur surface-50, surface-100 et surface-200. |
| `accent` | `#155e75` | `#5fb3c9` | Couleur pétrole de CommerceHub : action principale (un seul bouton plein par vue), liens, onglet actif, statut « expédiée ». Comme texte, sur surface-50, surface-100, surface-200 et accent-subtle. |
| `accent-hover` | `#0f4c5f` | `#7fc4d6` | Survol et pression de l'action principale. |
| `on-accent` | `#ffffff` | `#0d1f25` | Texte et icônes posés sur accent ou accent-hover. Jamais de blanc littéral : en sombre, l'accent s'éclaircit et demande un texte foncé. |
| `accent-subtle` | `#e3f0f3` | `#163640` | Fond de la ligne ou de l'option sélectionnée, fond des badges d'information, texte en accent. |
| `focus-ring` | `{accent}` | `{accent}` | Anneau de focus clavier : 2px plein, décalé de 2px. Au moins 3:1 sur toutes les surfaces. |
| `success` | `#1d6b3a` | `#6fcf8e` | Texte et icône des états réussis : commande payée, en stock, accès actif. Sur success-subtle et surface-100. |
| `success-subtle` | `#e4f3e9` | `#183a25` | Fond des badges de succès. |
| `warning` | `#8a5300` | `#f0b45a` | Texte et icône des états à surveiller : en attente de paiement, stock faible, accès en attente, approche du seuil de TVA. Sur warning-subtle et surface-100. |
| `warning-subtle` | `#fbf0dc` | `#3d2c12` | Fond des badges d'avertissement. |
| `danger` | `#b42318` | `#f28b82` | Texte et icône des erreurs et actions destructrices : paiement refusé, rupture, impayé, message d'erreur d'un champ. Sur danger-subtle et surface-100. |
| `danger-subtle` | `#fbe7e5` | `#45211d` | Fond des badges d'erreur et des bandeaux d'erreur. |

### 4.2 Règles d'usage

- Fond de page `surface-50` ; cartes, panneaux, champs et lignes de tableau en `surface-100` ; fonds discrets (en-tête de tableau, survol, filtres, bouton secondaire) en `surface-200`.
- Texte principal en `ink`, texte secondaire en `ink-muted`. Les deux restent au-dessus de 4.5:1 sur les trois surfaces, en clair comme en sombre.
- `accent` (pétrole) pour l'action principale, les liens et l'élément actif. **Un seul bouton plein en `accent` par vue.** Le texte posé dessus est en `on-accent`, jamais en blanc littéral : en thème sombre, l'accent s'éclaircit et le texte devient foncé.
- `accent-subtle` pour la ligne ou l'option sélectionnée, avec le texte en `accent`.
- Contours de contrôles en `border-strong` (3:1 minimum) ; filets décoratifs en `border`.
- Statuts : `success`, `warning`, `danger` en texte et icône, sur leur fond `*-subtle`. Succès et danger ont une clarté proche : c'est le libellé qui les distingue, jamais la couleur seule.

#### Correspondance des statuts métier

| Statut | Token | Libellé affiché |
|---|---|---|
| Commande en attente de paiement | `warning` | En attente de paiement |
| Commande payée | `success` | Payée |
| Commande expédiée, accès livré | `accent` | Expédiée, Livré |
| Commande annulée, remboursée | `ink-muted` sur `surface-200` | Annulée, Remboursée |
| Paiement refusé, abonnement impayé | `danger` | Paiement refusé, Impayé |
| En stock / stock faible / rupture | `success` / `warning` / `danger` | En stock, Plus que 3, Rupture |
| Accès numérique en attente (délai de rétractation) | `warning` | Disponible le 29/01 |
| Virement Stripe rapproché / avec écart | `success` / `warning` | Rapproché, Écart à vérifier |

### 4.3 Contrastes vérifiés

Calculés selon la formule WCAG pour chaque thème. Tous les couples texte et fond du système dépassent le minimum ; voici les plus contraints.

| Couple | Clair | Sombre | Minimum |
|---|---|---|---|
| `ink` sur `surface-100` | 16.6:1 | 14.7:1 | 4.5:1 |
| `ink-muted` sur `surface-200` | 6.1:1 | 6.6:1 | 4.5:1 |
| `accent` sur `surface-100` | 7.3:1 | 7.1:1 | 4.5:1 |
| `on-accent` sur `accent` | 7.3:1 | 7.1:1 | 4.5:1 |
| `success` sur `success-subtle` | 5.7:1 | 6.6:1 | 4.5:1 |
| `warning` sur `warning-subtle` | 5.6:1 | 7.3:1 | 4.5:1 |
| `danger` sur `danger-subtle` | 5.5:1 | 5.9:1 | 4.5:1 |
| `border-strong` sur `surface-200` | 3.3:1 | 3.3:1 | 3:1 |
| `accent` sur `surface-200` | 6.3:1 | 6.3:1 | 3:1 (anneau de focus) |

---

## 5. Typographie

### 5.1 Familles

| Clé | Pile CSS | Rôle | Chargement |
|---|---|---|---|
| `sans` | `"Instrument Sans", system-ui, sans-serif` | Tout le texte | Google Fonts, graisses 400, 500 et 600 |
| `mono` | `"IBM Plex Mono", ui-monospace, monospace` | Identifiants : commandes, factures, SKU, codes | Google Fonts, graisse 400 |

### 5.2 Échelle

| Style | Famille | Taille / interligne | Graisse | Approche | Usage |
|---|---|---|---|---|---|
| `display` | sans | 40px / 44px | 600 | -0.02em | Titre de page d'accueil de la vitrine, une fois par page. |
| `heading-1` | sans | 30px / 36px | 600 | -0.01em | Titre de page (fiche produit, détail de commande). |
| `heading-2` | sans | 22px / 28px | 600 | 0 | Titre de section ou de carte. |
| `heading-3` | sans | 17px / 24px | 600 | 0 | Sous-titre, titre de bloc dans un formulaire. |
| `body` | sans | 15px / 22px | 400 | 0 | Texte courant, cellules de tableau, contenu des champs. |
| `body-sm` | sans | 13px / 18px | 400 | 0 | Aide sous un champ, métadonnées, mentions. |
| `label` | sans | 13px / 16px | 500 | 0 | Libellés de champs, boutons compacts, badges, en-têtes de colonne. |
| `mono` | mono | 13px / 18px | 400 | 0 | Numéros de commande, de facture, SKU, identifiants et codes promo. |

### 5.3 Règles

- Deux familles, hébergées avec l'application par `next/font` (le navigateur du client ne contacte pas Google) : **Instrument Sans** (`sans`) pour tout le texte, **IBM Plex Mono** (`mono`) pour les identifiants.
- Échelle : `display` (accueil de la vitrine, une fois par page), `heading-1` (titre de page), `heading-2` (section, carte), `heading-3` (bloc de formulaire), `body` (texte courant, cellules), `body-sm` (aide, mentions), `label` (libellés, boutons compacts, badges, en-têtes de colonne), `mono` (identifiants).
- Prix et quantités : `font-variant-numeric: tabular-nums`. Un prix barré (ancien prix) est en `ink-muted`, le prix courant en `ink`.

---

## 6. Espacements, rayons, ombres et mise en page

### 6.1 Espacements (grille de 4px)

| Token | Valeur | Usage |
|---|---|---|
| `space-1` | 4px | Écart entre une icône et son libellé, entre un badge et son texte. |
| `space-2` | 8px | Écart entre éléments d'un même groupe (boutons voisins, lignes d'une liste compacte). |
| `space-3` | 12px | Marge intérieure des champs et des cellules de tableau. |
| `space-4` | 16px | Marge intérieure des cartes, écart entre champs d'un formulaire. |
| `space-6` | 24px | Écart entre sections d'une carte, gouttière de la grille produits. |
| `space-8` | 32px | Écart entre blocs de page. |
| `space-12` | 48px | Respiration en haut et bas de page, entre grandes sections de la vitrine. |

### 6.2 Rayons

| Token | Valeur | Usage |
|---|---|---|
| `radius-sm` | 4px | Badges, cases à cocher. |
| `radius-md` | 6px | Boutons, champs, sélecteurs, vignettes produit. |
| `radius-lg` | 10px | Cartes, dialogues, menus déroulants. |
| `radius-full` | 999px | Pastilles de filtre et compteur du panier. |

### 6.3 Ombre

| Token | Clair | Sombre | Usage |
|---|---|---|---|
| `shadow-overlay` | `0 8px 24px rgba(34, 30, 26, 0.12)` | `0 8px 24px rgba(0, 0, 0, 0.5)` | Seulement ce qui flotte au-dessus de la page : menus, dialogues, notifications. Les cartes ont un filet border, pas d'ombre. |

### 6.4 Mise en page

- Grille de 4px : `space-1` (4) à `space-12` (48). Champs et cellules en `space-3`, cartes en `space-4`, gouttière de la grille produits en `space-6`, blocs de page en `space-8`.
- Rayons : `radius-sm` pour les badges, `radius-md` pour les boutons, champs et vignettes, `radius-lg` pour les cartes et dialogues, `radius-full` pour les pastilles de filtre et le compteur du panier.
- Vitrine : mobile d'abord, une colonne sous 640px, contenu limité à 1200px de large. Back-office : navigation latérale, tableaux denses, actions de ligne alignées à droite.

---

## 7. États et interaction

- Survol : le fond passe d'une surface à la suivante (`surface-100` vers `surface-200`) ; l'action principale passe à `accent-hover`.
- Focus clavier : anneau `focus-ring` de 2px plein, décalé de 2px, sur tout élément interactif. Jamais supprimé.
- Désactivé : opacité 0.5 et curseur `not-allowed`, avec la raison à côté quand elle n'est pas évidente (« Rupture de stock »).
- Chargement : squelettes en `surface-200`, jamais d'écran vide.
- Mouvement : transitions de 120 à 160 ms sur la couleur et l'opacité uniquement ; aucune animation quand `prefers-reduced-motion` est actif.

---

## 8. Iconographie

- Pas de jeu d'icônes propre à CommerceHub : utiliser **Lucide** (open source), trait de 1.5px, 20px dans le back-office et 24px dans la vitrine, couleur héritée du texte (`ink`, `ink-muted` ou la couleur du statut).
- Une icône accompagne un libellé ; seule, elle porte un `aria-label`. Pas d'emoji.
- Pas de logo pour l'instant : le nom « CommerceHub » s'écrit en `heading-3`, couleur `ink`.

---

## 9. Composants

Les composants du design system sont des **références** en React 18 (exposées sous `window.CommerceHub`, style dans les classes `ch-*` qui ne lisent que les tokens). Dans le projet Next.js, ils sont réécrits avec Tailwind et les mêmes tokens, en gardant leurs props, leurs règles et leur comportement d'accessibilité.

### 9.1 Vue d'ensemble

| Composant | Rôle | Props principales | Écrans qui l'utilisent |
|---|---|---|---|
| `Button` | Action | `variant` (`primary`, `secondary`, `ghost`, `danger`), `size` (`md`, `sm`), `loading`, `disabled`, `disabledReason` | Tous |
| `TextField` | Saisie | `label`, `hint`, `error`, `required`, `mono` + attributs d'un `input` | V4, V9, B2, B5, B8 |
| `ErrorSummary` | Récapitulatif des erreurs à l'envoi | `errors` (`{ fieldId, message }`), `title`, `focusOnShow` | V4, B2 |
| `StatusBadge` | Statut métier | `status` (clé métier) ou `tone` + `children` | V5 à V9, B3, B4, B5, B6, B7, B9 |
| `Price` | Montant | `amount` (centimes), `currency`, `compareAt`, `suffix`, `size` | V1 à V5, V8, B3, B4, B9 |
| `ProductCard` | Produit dans une grille | `title`, `price`, `href`, `imageSrc`, `meta`, `status`, `onAdd`, `addLabel`, `headingLevel` | V1 |
| `DataTable` | Liste de données du back-office | `columns` (`key`, `header`, `align`, `mono`, `link`, `render`), `rows`, `rowHref`, `caption`, `emptyMessage` | B1, B3, B5, B6, B7, B9 |

Les identifiants d'écrans (V1 à V9, B0 à B9) sont ceux de ecrans.md.

### 9.2 Button

- **primary** (`accent`, texte `on-accent`) : l'action pour laquelle la page existe (« Payer », « Passer commande », « Enregistrer »). Un seul par vue.
- **secondary** (par défaut, contour `border-strong`) : les autres actions.
- **ghost** (texte `accent`, sans fond) : actions tertiaires (« Continuer mes achats »).
- **danger** (texte et contour `danger`) : actions destructrices ou irréversibles (« Annuler la commande », « Émettre un avoir »), toujours suivies d'une confirmation.
- `loading` désactive le bouton et annonce `aria-busy`. `disabled` avec `disabledReason` garde le bouton atteignable au clavier (`aria-disabled`) et annonce la raison (« Rupture de stock ») ; sans raison, un bouton désactivé n'est plus atteignable, donc la raison s'affiche à côté.
- Hauteur 40px, 32px en `sm`. Libellé : un verbe en casse de phrase, jamais « OK » ou « Valider ».

### 9.3 TextField et ErrorSummary

- Le libellé est toujours visible, jamais remplacé par le placeholder. `required` ajoute un astérisque ; `mono` sert aux codes (code promo, n° de TVA, SKU).
- L'aide (`hint`, en `ink-muted`) et l'erreur (`error`, en `danger`) sont reliées au champ par `aria-describedby` ; l'erreur pose `aria-invalid` et passe le contour en `danger`. La zone d'erreur est toujours présente et annoncée (`aria-live="polite"`).
- Les messages reprennent ceux de ecrans.md, section 6.2. Ils apparaissent après la saisie ou à l'envoi, jamais pendant la frappe.
- À l'envoi d'un formulaire en erreur, `ErrorSummary` s'affiche en haut, prend le focus, est annoncé (`role="alert"`) et liste les erreurs en liens vers les champs. Il complète les messages sous les champs, il ne les remplace pas.

### 9.4 StatusBadge

Un mot, une pastille, une couleur d'état. Le libellé est toujours présent.

| Clé `status` | Ton | Libellé par défaut |
|---|---|---|
| `pending_payment` | warning | En attente de paiement |
| `paid` | success | Payée |
| `shipped` | info | Expédiée |
| `delivered` | info | Livré |
| `canceled` | neutral | Annulée |
| `refunded` | neutral | Remboursée |
| `payment_failed` | danger | Paiement refusé |
| `past_due` | danger | Impayé |
| `in_stock` | success | En stock |
| `low_stock` | warning | Stock faible |
| `out_of_stock` | danger | Rupture |
| `access_pending` | warning | Accès en attente |
| `access_active` | success | Accès actif |
| `reconciled` | success | Rapproché |
| `mismatch` | warning | Écart à vérifier |

Tons : `info` (`accent` sur `accent-subtle`), `success`, `warning` et `danger` sur leur fond `*-subtle`, `neutral` (`ink-muted` sur `surface-200`) pour ce qui est terminé sans suite. `children` remplace le libellé par défaut (« Disponible le 29/01 » pour un accès en attente). Les clés reprennent les statuts du modèle (modelisation.md, section 7).

### 9.5 Price

- `amount` est un entier en centimes, comme dans l'API : `16800` donne « 168,00 € ». Le front n'arrondit ni ne calcule jamais un prix.
- `compareAt` affiche l'ancien prix barré en `ink-muted`, annoncé « Prix d'origine » ; il est ignoré s'il n'est pas supérieur au prix. `suffix` sert aux abonnements (« / mois »).
- Chiffres tabulaires ; tailles `sm`, `md` et `lg` (total d'une commande, fiche produit).

### 9.6 ProductCard

- Image (ou emplacement neutre en `surface-200`), badge de statut, titre en lien vers la fiche, une ligne d'information (variante et délai, « Accès en ligne 12 mois », « Abonnement, sans engagement »), prix et bouton d'ajout.
- Le bouton porte un nom accessible qui inclut le produit (« Ajouter T-shirt coton bio au panier »). En rupture, il reste atteignable mais indisponible, avec la raison annoncée.
- `headingLevel` respecte la hiérarchie des titres de la page (3 par défaut). Grille avec la gouttière `space-6` : une colonne sous 640px, trois ou quatre au-delà.

### 9.7 DataTable

- En-tête discret en `surface-200`, lignes séparées par des filets `border`, montants et quantités alignés à droite (`align: 'right'`), identifiants en `mono`.
- `rowHref` et une colonne `link: true` (en général le numéro) : cette cellule devient un vrai lien vers le détail, accessible au clavier ; un clic n'importe où sur la ligne le suit pour la souris.
- `caption` donne un titre lu par les lecteurs d'écran. Pagination et filtres au-dessus du tableau, dans l'URL. Sur petit écran, le tableau défile dans son cadre.

---

## 10. Accessibilité

Objectif : **WCAG 2.2 niveau AA**, vérifié avec le **RGAA** (référentiel français) avant toute vente réelle. Ces règles s'appliquent à chaque écran, vitrine comme back-office.

- **Contrastes.** Texte en `ink` ou `ink-muted` sur les surfaces, statuts sur leur fond `*-subtle`, texte sur `accent` en `on-accent` : 4.5:1 minimum dans les deux thèmes. Contours de contrôles (`border-strong`) et anneau `focus-ring` : 3:1 minimum. Une nouvelle couleur ne s'ajoute qu'avec ces rapports vérifiés.
- **Jamais la couleur seule.** Un statut a toujours un libellé (`StatusBadge`), une erreur un texte, un lien se distingue autrement que par sa couleur (soulignement au survol et au focus, ou position sans ambiguïté).
- **Clavier.** Tout ce qui se clique s'atteint et s'active au clavier, dans l'ordre de lecture, avec l'anneau `focus-ring` visible. Pas de piège au clavier dans les menus et dialogues ; Échap les ferme et le focus revient à l'élément d'origine. Un lien « Aller au contenu » ouvre chaque page.
- **Noms accessibles.** Chaque bouton et lien dit ce qu'il fait hors contexte (« Ajouter T-shirt coton bio au panier », pas « Ajouter ») ; une icône seule porte un `aria-label`. Chaque image produit a un `alt` descriptif ; une image décorative a `alt=""`.
- **Formulaires.** Libellé visible et relié à chaque champ, champs obligatoires signalés, `autocomplete` renseigné (e-mail, adresse, carte gérée par Stripe Elements). Erreurs : message sous le champ (`TextField`, annoncé) et récapitulatif en haut à l'envoi (`ErrorSummary`, qui prend le focus).
- **Structure.** Un seul `h1` par page, des titres sans saut de niveau, des zones repères (`header`, `nav`, `main`, `footer`), `lang="fr"`, un titre de page (`<title>`) unique par écran.
- **Indisponible mais compréhensible.** Un bouton indisponible pour une raison métier (rupture, abonnement non actif) garde le focus et annonce sa raison (`disabledReason`).
- **Changements d'état annoncés.** Ajout au panier, statut de paiement qui passe à « Payée », code promo refusé : annoncés dans une zone `aria-live="polite"` sans déplacer le focus.
- **Zoom et petits écrans.** Tout reste lisible et utilisable à 200 % de zoom et à 320px de large, sans défilement horizontal, sauf les tableaux de données, qui défilent dans leur cadre (`DataTable`).
- **Cibles.** 24px minimum pour toute cible cliquable ; 40px pour les boutons (`Button`), 32px en taille `sm`.
- **Mouvement.** Rien ne bouge de lui-même ; avec `prefers-reduced-motion`, les animations s'arrêtent. Aucune limite de temps sans possibilité de la prolonger (réservation de stock au checkout : prévenir et proposer de prolonger).
- **Vérification.** Tests automatiques (axe-core avec Playwright) sur chaque écran ; parcours d'achat testé au clavier seul et avec un lecteur d'écran (NVDA, VoiceOver) à chaque niveau ; audit RGAA et déclaration d'accessibilité avant toute mise en vente.

Le contexte réglementaire (directive européenne sur l'accessibilité, exemption des micro-entreprises) et les critères par niveau sont dans feuille-de-route.md, section 6.8.

Vérifications déjà faites sur le design system : contrastes calculés dans les deux thèmes (section 4.3), aperçus des composants contrôlés avec axe-core (critères WCAG A et AA) en clair et en sombre sans violation, et parcours au clavier des cartes produits et du tableau. Un test automatique ne repère qu'une partie des défauts : l'audit RGAA reste nécessaire avant toute vente réelle.

Vitrine N0 (section 11.4) : parcours V1 à V5 sans violation WCAG A ou AA en clair, en sombre et sur mobile, vérifié par axe-core à chaque pull request.

---

## 11. Intégration dans Next.js et Tailwind

### 11.1 Les tokens en variables CSS

Chaque token devient une variable CSS. Le thème sombre s'applique avec `data-theme="dark"` sur `<html>`.

```css
/* styles/tokens.css, généré à partir de tokens.json */
:root, [data-theme="light"] {
  --surface-50: #faf8f5;
  --surface-100: #ffffff;
  --surface-200: #f2eee8;
  --border: #e3ddd4;
  --border-strong: #8a8277;
  --ink: #221e1a;
  --ink-muted: #5f584f;
  --accent: #155e75;
  --accent-hover: #0f4c5f;
  --on-accent: #ffffff;
  --accent-subtle: #e3f0f3;
  --focus-ring: var(--accent);
  --success: #1d6b3a;
  --success-subtle: #e4f3e9;
  --warning: #8a5300;
  --warning-subtle: #fbf0dc;
  --danger: #b42318;
  --danger-subtle: #fbe7e5;
  --shadow-overlay: 0 8px 24px rgba(34, 30, 26, 0.12);
}

[data-theme="dark"] {
  --surface-50: #161412;
  --surface-100: #1f1c19;
  --surface-200: #2a2622;
  --border: #3a352f;
  --border-strong: #7d756b;
  --ink: #f3eee7;
  --ink-muted: #b3aba0;
  --accent: #5fb3c9;
  --accent-hover: #7fc4d6;
  --on-accent: #0d1f25;
  --accent-subtle: #163640;
  --focus-ring: var(--accent);
  --success: #6fcf8e;
  --success-subtle: #183a25;
  --warning: #f0b45a;
  --warning-subtle: #3d2c12;
  --danger: #f28b82;
  --danger-subtle: #45211d;
  --shadow-overlay: 0 8px 24px rgba(0, 0, 0, 0.5);
}

:root {
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-6: 24px;
  --space-8: 32px;
  --space-12: 48px;
  --radius-sm: 4px;
  --radius-md: 6px;
  --radius-lg: 10px;
  --radius-full: 999px;
  --font-sans: "Instrument Sans", system-ui, sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, monospace;
}
```

Ce fichier se génère à partir de `tokens.json` par un petit script, pour que les valeurs ne soient jamais recopiées à la main.

### 11.2 Configuration Tailwind

Exposer chaque token en variable CSS (`--surface-50`, `--accent`, `--space-4`...), le thème sombre sous `[data-theme="dark"]`, puis brancher Tailwind sur ces variables pour que les classes suivent le thème.

La vitrine utilise **Tailwind 4**, qui se configure en CSS, dans `app/globals.css` (extrait ; détail en section 11.4) :

```css
@import "tailwindcss";
@import "../styles/tokens.css";
@custom-variant dark (&:where([data-theme="dark"], [data-theme="dark"] *));

@theme inline {
  --color-surface-50: var(--surface-50);
  --color-ink: var(--ink);
  --color-accent: var(--accent);
  --color-on-accent: var(--on-accent);
  /* ... une ligne par couleur ; les rayons et les polices sont lus directement dans tokens.css */
}
```

Pour mémoire, la même correspondance avec Tailwind 3 :

```js
// tailwind.config.js (extrait)
theme: {
  extend: {
    colors: {
      surface: { 50: 'var(--surface-50)', 100: 'var(--surface-100)', 200: 'var(--surface-200)' },
      ink: { DEFAULT: 'var(--ink)', muted: 'var(--ink-muted)' },
      accent: { DEFAULT: 'var(--accent)', hover: 'var(--accent-hover)', subtle: 'var(--accent-subtle)', on: 'var(--on-accent)' },
      border: { DEFAULT: 'var(--border)', strong: 'var(--border-strong)' },
      success: { DEFAULT: 'var(--success)', subtle: 'var(--success-subtle)' },
      warning: { DEFAULT: 'var(--warning)', subtle: 'var(--warning-subtle)' },
      danger: { DEFAULT: 'var(--danger)', subtle: 'var(--danger-subtle)' },
    },
    borderRadius: { sm: 'var(--radius-sm)', md: 'var(--radius-md)', lg: 'var(--radius-lg)', full: 'var(--radius-full)' },
    boxShadow: { overlay: 'var(--shadow-overlay)' },
    fontFamily: { sans: 'var(--font-sans)', mono: 'var(--font-mono)' },
  },
}
```

Charger les polices avec `next/font` (Instrument Sans 400, 500, 600 ; IBM Plex Mono 400), qui les sert depuis l'application, sans appel à Google depuis le navigateur du client. En N0, la vitrine utilise `next/font/local` sur les fichiers des paquets `@fontsource` plutôt que `next/font/google` : le résultat est le même pour le client, et la construction ne dépend pas du réseau (section 11.4).

Pour que les variantes `dark:` de Tailwind suivent le même attribut : `@custom-variant dark (...)` avec Tailwind 4, comme ci-dessus, ou `darkMode: ['selector', '[data-theme="dark"]']` avec Tailwind 3. Au départ, le thème suit le réglage du système : un petit script placé avant le premier affichage pose `data-theme` d'après `prefers-color-scheme`, pour éviter un flash. Un choix enregistré côté client (clair, sombre, système) pourra s'y ajouter plus tard dans « Mon compte », sans refonte.

### 11.3 Où vivent les composants

| Élément | Emplacement proposé dans le dépôt |
|---|---|
| `tokens.json` (copie du design system) et `tokens.css` généré | `storefront/styles/` |
| Composants réécrits avec Tailwind | `storefront/components/ui/` (`Button.tsx`, `TextField.tsx`...) |
| Tests d'accessibilité (axe-core avec Playwright) | `storefront/tests/a11y/` |

Le back-office réutilise les mêmes composants (voir les choix à trancher, section 14).

### 11.4 La vitrine en N0

Mise en place avec l'issue #11 (23 décembre 2026), dans `storefront/`.

| Élément | Choix | Pourquoi |
|---|---|---|
| Cadre | Next.js 16 (App Router), React 19 | Version courante ; les écrans sont des composants serveur, les formulaires des actions serveur qui marchent sans JavaScript |
| Styles | Tailwind 4, configuré en CSS (`@theme inline`) | Version courante ; Tailwind lit les variables de `tokens.css`, les classes suivent donc le thème |
| Typage | TypeScript 5.9 | TypeScript 7, la réécriture native, n'expose pas encore l'API dont Next.js se sert |
| Polices | `next/font/local` sur les fichiers `@fontsource` | Même résultat que `next/font/google` pour le client, construction sans réseau |
| Tokens | `styles/tokens.json` source, `npm run tokens` génère `tokens.css` | Les valeurs ne sont jamais recopiées ; la CI échoue si `tokens.css` n'est pas à jour (`npm run tokens:check`) |
| Composants | `Button` et `Price` dans `components/ui/` | Ce que N0 demande (section 12) ; mêmes props et mêmes règles que les références |
| Paiement | Payment Element de Stripe, apparence reprise des tokens du thème actif | Correspondance de la section 15.6, mise à jour quand le thème change |

Règles apprises en route :

- **Les styles de base vont dans la couche `base` de Tailwind** (`@layer base`). Une règle globale écrite hors couche, comme la couleur des liens, passe devant les classes utilitaires : le texte d'un lien en forme de bouton devenait de la couleur de son fond.
- **axe-core classe « à vérifier » un contraste qu'il ne sait pas trancher**, y compris un texte de la couleur de son fond (1:1), qu'il croit caché exprès. Les tests de la vitrine traitent donc tout contraste « à vérifier » comme une erreur : la vitrine n'a ni texte sur image ni dégradé.
- **Vérifier à l'œil en plus d'axe-core** : c'est une capture d'écran qui a révélé le défaut ci-dessus.

Tests : `npm run test:a11y` parcourt V1 à V5 avec axe-core (critères WCAG 2.0, 2.1 et 2.2, niveaux A et AA) en clair, en sombre et sur mobile, contre une API simulée (`tests/mock-api.mjs`) ; un job de la CI les lance sur chaque pull request.

---

## 12. Arrivée par niveau

| Niveau | Ce qui arrive du design system |
|---|---|
| N0 | Tokens et `tokens.css`, polices, `Button`, `Price` : de quoi acheter un produit de bout en bout. Avancés de N2 : le thème sombre (il vient des tokens) et les tests axe-core dans la CI (section 11.4) |
| N1 | `TextField`, `DataTable`, `StatusBadge` (statuts du catalogue) dans le back-office |
| N2 | `ProductCard`, `ErrorSummary`, parcours au clavier (thème sombre et tests axe-core : en place dès N0) |
| N3 | `StatusBadge` pour les statuts de commande et de paiement |
| N4 | `StatusBadge` pour le stock (`in_stock`, `low_stock`, `out_of_stock`), `disabledReason` sur l'ajout au panier |
| N5 | `Price` avec `compareAt` (promotions) ; statuts des virements (`reconciled`, `mismatch`) |
| N6, N6b | Statuts des accès et des abonnements (`access_pending`, `access_active`, `past_due`), `Price` avec `suffix` |
| Avant toute vente | Audit RGAA et déclaration d'accessibilité |

---

## 13. Faire évoluer le design system

1. **Modifier d'abord le design system en ligne** (tokens, composant, règle du brand book), sur un changement à la fois.
2. **Vérifier les contrastes** de toute couleur ajoutée ou modifiée, dans les deux thèmes, et repasser axe-core sur les aperçus touchés.
3. **Mettre à jour ce document** dans le même temps, puis `tokens.css` dans le dépôt.
4. **Consigner les décisions structurantes dans un ADR** (changement de police, nouvelle couleur d'accent, nouveau composant).
5. **Ajouter un composant seulement quand un écran en a besoin**, avec ses props, ses règles d'usage et son comportement d'accessibilité.

---

## 14. Choix à trancher

- **Teinte d'accent** : le pétrole (`#155e75` en clair, `#5fb3c9` en sombre) est une proposition, à confirmer avant N2. **Décidé le 19 décembre 2026** : on garde le pétrole ; ses contrastes sont vérifiés dans les deux thèmes. À revoir seulement si un logo arrive.
- **Polices** : Instrument Sans et IBM Plex Mono, servies par Google Fonts ou hébergées avec l'application (`next/font` les héberge automatiquement). **Décidé le 19 décembre 2026** : hébergées avec l'application par `next/font`, sans appel à Google depuis le navigateur du client (question RGPD évitée).
- **Icônes** : Lucide (proposé) ou un autre jeu open source. **Décidé le 19 décembre 2026** : Lucide, importé icône par icône.
- **Logo** : aucun pour l'instant ; le nom s'écrit en texte. **Décidé le 19 décembre 2026** : aucun logo pour l'instant.
- **Base de composants** : réécrire les composants à la main avec Tailwind (proposé, plus formateur) ou partir de shadcn/ui en l'adaptant aux tokens. **Décidé le 19 décembre 2026** : composants écrits à la main avec Tailwind ; pour les composants interactifs complexes (fenêtre modale, menu déroulant, liste à suggestions), partir des primitives sans style de Radix, la base de shadcn/ui, plutôt que de recoder la gestion du focus.
- **Partage entre vitrine et back-office** : un dossier commun dans le même projet Next.js, ou un paquet partagé si le back-office devient une application séparée. **Décidé le 19 décembre 2026** : un seul projet Next.js avec un dossier commun ; séparation seulement si le back-office devient une application à part.
- **Thème par défaut** : suivre le réglage du système (`prefers-color-scheme`) ou proposer un choix explicite à l'utilisateur. **Décidé le 19 décembre 2026** : suivre le réglage du système (section 11.2).
- **Catalogue de composants** : les aperçus du design system suffisent, ou ajout de Storybook dans le dépôt à partir de N2. **Décidé le 19 décembre 2026** : pas de Storybook ; les aperçus du design system et les tests axe-core avec Playwright suffisent.
- **Sélecteur de thème dans la vitrine** : les maquettes montrent le thème clair et le thème sombre côte à côte, mais l'en-tête n'a pas encore de bouton pour passer de l'un à l'autre. À décider avec le thème par défaut : pas de bouton (le système décide), ou un bouton à trois positions (clair, sombre, système) dans l'en-tête et dans « Mon compte ». **Décidé le 19 décembre 2026** : pas de bouton au départ ; un choix clair, sombre ou système pourra s'ajouter plus tard dans « Mon compte ».

---

## 15. Maquettes des écrans

Les écrans de la vitrine sont maquettés dans Claude Design, dans le fichier [CommerceHub - Parcours d'achat](https://claude.ai/artifact/XsdPbUUihDEeLy86pS7oVK). Ce design system y est installé : les maquettes utilisent ses tokens et ses composants, et non des copies.

### 15.1 Contenu

Le parcours d'achat V1 à V5 (voir ecrans.md), sur une boutique de démonstration mixte : un t-shirt livré, une formation en ligne, un guide PDF, un abonnement et une prestation sur rendez-vous.

| Écran | Bureau, clair | Mobile, clair | Bureau, sombre | Mobile, sombre |
|---|---|---|---|---|
| V1 Liste des produits | oui | oui | oui | oui |
| V2 Fiche produit | oui | oui | oui | oui |
| V3 Panier | oui | oui | oui | oui |
| V4 Checkout | oui | oui | oui | oui |
| V5 Confirmation | oui | oui | oui | oui |

Soit 20 écrans, plus le composant d'en-tête de la vitrine.

S'y ajoutent les variantes par type de produit, dans les mêmes quatre versions (24 écrans) : la fiche produit numérique, prestation, accès en ligne et abonnement (un seul composant, « Fiche produit selon le type »), le checkout d'un panier sans colis et sa confirmation. Largeurs : 1440 px en bureau, 390 px en mobile. Sur le canevas, une rangée par combinaison : bureau clair, mobile clair, bureau sombre, mobile sombre.

Ce que les maquettes montrent du métier :

- les trois statuts de stock sur les cartes produits (en stock, `low_stock`, rupture avec le bouton désactivé et sa raison) ;
- les prix barrés (`compareAt`) et le suffixe d'abonnement (`/ mois`) ;
- le code promo dans le panier et le détail de la TVA (« dont TVA ») à chaque total ;
- au checkout : l'option « J'achète pour une entreprise », la livraison seulement pour le produit physique, le choix d'accès immédiat ou différé à la formation avec la case de renonciation au droit de rétractation, et le paiement par Stripe Payment Element ;
- à la confirmation, un réglage du statut de paiement (payé, en attente, échoué) pour voir les trois messages.

Le prototype est cliquable : de la liste au panier, puis au checkout ; « Payer » affiche le résumé des erreurs (`ErrorSummary`) tant que le formulaire est incomplet, puis mène à la confirmation.

### 15.2 Une seule source par écran

Chaque écran est dessiné une seule fois, en bureau et en thème clair. Les autres versions le reprennent tel quel :

- la version **mobile** affiche le même écran dans un cadre de 390 px ;
- la version **sombre** affiche le même écran dans un cadre qui porte `data-theme="dark"`, exactement comme le fera `<html data-theme="dark">` dans Next.js (section 11.1).

Une modification d'un écran se retrouve donc dans ses quatre versions. L'en-tête de la vitrine est lui aussi un composant partagé par tous les écrans.

### 15.3 Le thème sombre appliqué aux écrans

Le thème sombre ne demande aucun style propre aux écrans : il vient entièrement des tokens (section 4.1). Ce qui change à l'écran :

- les fonds passent sur `surface-50`, `surface-100` et `surface-200` sombres, et les emplacements de photo prennent la teinte de surface correspondante ;
- l'accent s'éclaircit (`#5fb3c9`) et le texte posé dessus devient foncé (`on-accent`), ce qui garde le contraste des boutons principaux, des pastilles de filtre actives et du compteur du panier ;
- les statuts (stock faible, rupture, payé) utilisent leurs couleurs sombres ;
- les champs, cases et boutons radio gardent une bordure visible sur fond sombre ;
- l'encart Stripe est une maquette : le vrai Payment Element se règle à part, avec l'API Appearance de Stripe (thème `night` et couleurs reprises des tokens).

Vérification faite : contrôle visuel des écrans en thème sombre. Les couples de couleurs utilisés sont ceux dont le contraste est vérifié en section 4.3. Les maquettes ne remplacent pas le passage d'axe-core sur les vraies pages, en place dès N0 (section 11.4).

### 15.4 Règles pour les maquettes suivantes

1. **Dessiner chaque nouvel écran une seule fois**, en bureau et en thème clair, avec les composants du design system.
2. **Ajouter ses versions mobile et sombre** en reprenant l'écran, sans le recopier.
3. **Ne jamais écrire de couleur en dur** dans une maquette : seulement les variables des tokens, pour que le thème sombre fonctionne sans retouche.
4. **Mettre à jour le design system d'abord** si un écran demande une nouvelle couleur ou un nouveau composant (section 13), puis mettre à jour la version du design system installée dans Claude Design.

### 15.5 Ce qui reste à maquetter

- La fiche d'une clé de licence, et le rappel des conditions d'un abonnement juste avant « S'abonner ».
- Les autres écrans de la vitrine : V6 Mes accès, V7 Mes rendez-vous, V8 Mes abonnements, V9 Mes factures et profil fiscal.
- Le back-office : B1 à B9.
- Le choix du thème dans « Mon compte », quand il sera ajouté (section 14).

### 15.6 Le paiement dans les maquettes

Le bloc de paiement du checkout est le Payment Element de Stripe (ecrans.md, section 10). Les maquettes en montrent l'allure : paiement express (Apple Pay, Google Pay), onglets Carte, PayPal et, pour une prestation, Virement, puis les champs de carte. Les noms des marques sont écrits en texte, sans leurs logos : les vrais boutons viennent de Stripe.

Dans le code, l'apparence du Payment Element se règle avec l'API Appearance de Stripe, à partir des tokens :

| Variable Stripe | Token |
|---|---|
| `colorPrimary` | `accent` |
| `colorBackground` | `surface-100` |
| `colorText` | `ink` |
| `colorTextSecondary` | `ink-muted` |
| `colorDanger` | `danger` |
| `fontFamily` | Instrument Sans |
| `borderRadius` | `radius-md` |

La vitrine passe les valeurs du thème actif, claires ou sombres, et les remet à jour quand le thème change.
