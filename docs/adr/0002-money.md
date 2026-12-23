# ADR 0002 - Représentation de Money

- Statut : proposé (accepté à la fusion de la pull request)
- Date : 2026-12-20
- Niveau : N0
- Versions lues : Saleor `main` au 18 décembre 2026 (3.24.0-a.0, commit `32422bc`), Medusa `develop` au 18 décembre 2026 (2.25.0, commit `2f8579b`)
- Issue : #5

## Contexte
Tous les modules manipulent des montants : prix, totaux de panier, TVA, remises, paiements, remboursements. Une erreur d'un centime se voit sur une facture, fausse un rapprochement avec Stripe et peut rendre une déclaration de TVA inexacte. Il faut une seule représentation, partagée par tous les modules (`shared/`), et une seule règle d'arrondi.

Contraintes :
- pas de nombre flottant : `0.1 + 0.2` ne vaut pas `0.3` ;
- les montants circulent entre modules, dans l'API JSON et vers Stripe ;
- certaines devises n'ont pas deux décimales (le franc CFA en a zéro, le dinar koweïtien trois) ;
- répartir une remise entre plusieurs lignes ne doit ni perdre ni créer de centime.

## Ce que j'avais conçu (étapes 1 et 2)
Implémenté dans `src/commercehub/shared/money.py` :
- `Money(amount: int, currency: str)` : un **entier en unités mineures** (les centimes) et un code ISO 4217. Objet immuable ;
- une table explicite des devises acceptées avec leur nombre de décimales ; une devise inconnue est refusée ;
- addition, soustraction et comparaison uniquement entre montants de même devise (sinon `CurrencyMismatch`) ; multiplication seulement par une quantité entière ;
- `Money.of("29.90", "EUR")` lit des unités majeures et refuse une saisie qui demanderait un arrondi ;
- `apply_rate(Decimal)` pour les taux (TVA, remise en pourcentage), avec **une seule règle d'arrondi** : `ROUND_HALF_UP`, au plus proche, à égale distance en s'éloignant de zéro ;
- `allocate(*poids)` répartit un montant au plus fort reste, sans perte ;
- en base, `bigint` + `currency` ; dans l'API, `{"amount": 2990, "currency": "EUR"}`.

## Ce que font Saleor et Medusa (étape 4)

**Saleor** :
- En base, un **décimal** : `DecimalField` à 20 chiffres dont 3 décimales (`DEFAULT_MAX_DIGITS = 20`, `DEFAULT_DECIMAL_PLACES = 3` dans `saleor/settings.py`), et une colonne `currency` à côté. Les champs `MoneyField` et `TaxedMoneyField` assemblent les deux (par exemple `total_net_amount` et `currency` dans `saleor/order/models.py`).
- En Python, la bibliothèque `prices` : `Money(amount: Decimal, currency)` et `TaxedMoney(net, gross)`. Additionner deux devises différentes lève une `ValueError`.
- L'arrondi se fait au moment voulu, par `quantize_price` (`saleor/core/prices.py`) : précision de la devise lue dans Babel, et `ROUND_HALF_UP` par défaut dans `prices`.

**Medusa** :
- Les montants sont en **unités majeures** (`10.99`, pas `1099`), portés par une classe `BigNumber` qui enveloppe la bibliothèque JavaScript bignumber.js, avec une précision par défaut de 20 chiffres (`packages/core/utils/src/totals/big-number.ts`).
- En base, chaque champ `model.bigNumber()` produit deux colonnes : la valeur numérique et une colonne `raw_<champ>` en JSON qui garde `{ value, precision }` (par exemple `unit_price` et `raw_unit_price` sur la ligne de panier).
- Les calculs passent par `MathBN` (`packages/core/utils/src/totals/math.ts`) ; la conversion à un nombre de décimales utilise l'arrondi par défaut de bignumber.js, au plus proche, à égale distance vers le haut.
- La devise est portée à côté du montant (`currency_code`), pas dans le même objet.

**Différences avec ma conception** :
- Les deux références stockent un **décimal** ; je stocke un **entier en unités mineures**.
- Saleor réunit montant et devise dans un même objet, comme moi. Medusa les sépare.
- Les deux gardent plus de précision que le centime (3 décimales pour Saleor, 20 chiffres pour Medusa), ce qui permet des prix unitaires à une fraction de centime.
- La règle d'arrondi est la même dans les trois : au plus proche, à égale distance en s'éloignant de zéro.
- Aucun des deux n'a d'équivalent direct à `allocate` dans le type montant : la répartition est faite dans le code des remises.

## Décision
Je garde ma conception :
- **Entier en unités mineures** : c'est exact sans configuration de précision, c'est un `bigint` en base, un entier en JSON, et c'est le format de Stripe (montants entiers en unités mineures), ce qui supprime une conversion à chaque appel et à chaque webhook.
- **Montant et devise dans un même objet**, comme Saleor : une addition entre devises différentes est impossible par construction, au lieu de dépendre de la discipline de chaque appel.
- **Une seule règle d'arrondi, `ROUND_HALF_UP`**, la même que les deux références, appliquée seulement dans `apply_rate`. La TVA est arrondie ligne par ligne puis figée (docs/modelisation.md, TAX_LINE).
- **Table de devises explicite** plutôt que Babel : la liste est courte, lisible, et une devise oubliée échoue tout de suite.

## Conséquences
- Facile : calculs exacts sans réglage, sérialisation triviale, rapprochement direct avec Stripe, tests de propriété simples (somme conservée, aller-retour par les unités majeures).
- Difficile : un prix unitaire inférieur au centime (vente au gramme, tarifs de gros) n'est pas représentable. Si le besoin arrive, le prix unitaire pourra devenir un `Decimal` dans le module `pricing`, le montant de la ligne restant un `Money` arrondi une seule fois.
- Dette acceptée : ajouter une devise demande de modifier `CURRENCIES` ; la vitrine formate elle-même les montants pour l'affichage (le `str()` de `Money` ne sert qu'aux journaux).

## Ce que j'ai appris
À compléter par Thomas après relecture.
