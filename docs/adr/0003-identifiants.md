# ADR 0003 - Identifiants : UUID v7 en base, préfixe de type dans l'API

- Statut : proposé (accepté à la fusion de la PR de l'issue #6)
- Date : 2026-12-19
- Niveau : N0
- Versions lues : Saleor 3.24.0-a.0 (branche main, commit 32422bc, 18 décembre 2026), Medusa 2.25.0 (branche develop, commit 2f8579b)
- Issue : #6

## Contexte
Chaque entité a besoin d'un identifiant stable, unique entre les modules (pas de clé étrangère entre schémas) et exposé dans l'API. Le choix est coûteux à changer une fois des données en base.

Contraintes :
- les identifiants servent de clé primaire : ils doivent rester performants dans les index B-tree ;
- un identifiant lu dans un journal ou une URL doit dire de quoi il s'agit ;
- le client voit un numéro lisible (`CH-000123`), distinct de l'identifiant technique.

## Ce que j'avais conçu (étapes 1 et 2)
- En base : `uuid` version 7, généré par `uuidv7()` (PostgreSQL 18) ou `uuid.uuid7()` (Python 3.14). Le début de l'identifiant est un horodatage : les valeurs se trient dans l'ordre de création et restent groupées dans les index, contrairement à UUID v4.
- Dans l'API : un préfixe de type suivi de l'UUID encodé (`prod_`, `var_`, `cart_`, `ord_`, `pay_`), calculé et relu par une seule fonction de `shared/`. Les identifiants sont typés dans le code (`OrderId`, `VariantId`) et jamais passés en chaînes nues.
- À trancher en N0 : l'encodage après le préfixe (UUID hexadécimal, ou base32 de Crockford, plus court).

## Ce que font Saleor et Medusa (étape 4)
**Saleor** a deux générations d'identifiants en base. `Order`, `OrderLine` et `Checkout` ont une clé primaire `UUIDField` remplie par `uuid4` ; `Order` garde un booléen `use_old_id` et `OrderLine` un `old_id` entier, traces d'une migration depuis des clés entières. `Product` et `ProductVariant` gardent la clé entière par défaut de Django. Dans l'API GraphQL, les objets ne montrent pas la clé brute : graphene en fait un identifiant global, le base64 de `Type:clé` (`graphene.Node.from_global_id` le relit dans `graphql/core/utils`). Le type est donc dans l'identifiant, mais illisible sans décodage.

**Medusa** génère tout côté application : `generateEntityId(id, prefix)` (`packages/core/utils/src/common/generate-entity-id.ts`) renvoie `préfixe_` suivi d'un ULID, 26 caractères en base32 de Crockford majuscule, horodatage en tête. La même chaîne sert en base (colonne texte) et dans l'API ; chaque modèle déclare son préfixe.

Ce que j'en retiens :
- les deux projets ont fini par mettre le type dans l'identifiant d'API ; Medusa le rend lisible, c'est ce que je veux ;
- Saleor montre ce que coûte un changement de clé après coup (champs `old_id`, double logique) : ça confirme de trancher dès N0 ;
- Medusa stocke une chaîne : une trentaine d'octets par clé et par index au lieu de 16 pour un `uuid` natif, et une comparaison texte au lieu d'une comparaison binaire. UUID v7 donne le même tri chronologique que l'ULID sans ce coût ;
- l'ULID de Medusa et notre encodage ont la même largeur (26 caractères, même alphabet) : 128 bits en base32 tiennent toujours en 26 caractères.

## Décision
- En base : `uuid` version 7, généré côté application par `EntityId.new()` (`uuid.uuid7()` de Python 3.14). `uuidv7()` de PostgreSQL 18 reste possible en valeur par défaut de colonne, les deux formats sont identiques.
- Dans l'API : `préfixe_` suivi des 128 bits en base32 de Crockford **minuscule**, 26 caractères, largeur fixe (`prod_01jfk3n6q4cj2t4h8v0p7d9x5e`). Plus court que l'hexadécimal (36 caractères avec tirets), sans lettres ambiguës (pas de i, l, o, u), et l'ordre alphabétique suit l'ordre de création.
- Une seule forme acceptée : minuscules, 26 caractères, préfixe du type attendu. Pas de tolérance aux majuscules ni aux tirets : une forme canonique unique évite deux chaînes pour un même identifiant dans les journaux et les caches.
- Code : `shared/ids.py` fournit `EntityId` ; chaque module déclare ses types dans son `public.py` (`class OrderId(EntityId, prefix="ord")`). Un préfixe ne peut servir qu'une fois (erreur à l'import), deux types différents ne sont jamais égaux, et mypy refuse un `CartId` à la place d'un `OrderId`. `EntityId.parse_any` relit un identifiant de type inconnu d'après son préfixe (journaux, outils d'administration).
- Préfixes de N0 : `prod` (produit), `var` (variante), `price` (prix), `cart` (panier), `cli` (ligne de panier), `ord` (commande), `oli` (ligne de commande), `pay` (paiement). Les suivants sont ajoutés avec leurs modules.

## Conséquences
- Facile : tri chronologique, pagination par clé, débogage (le type se lit dans l'identifiant), génération côté application sans aller-retour en base.
- Difficile : deux formes à maintenir (base et API) ; toute erreur dans la fonction de conversion touche tous les modules, d'où des tests de propriété sur l'aller-retour.
- Vérifié par les tests : aller-retour UUID, texte, UUID sur des UUID quelconques (Hypothesis), conservation de l'ordre, refus des formes non canoniques (longueur, majuscules, lettres exclues, dépassement de 128 bits, mauvais préfixe), unicité des préfixes.
- Le registre des préfixes ne connaît un type qu'une fois son module importé : `parse_any` suppose que l'application a chargé ses modules. Le démarrage de l'API devra importer les `public.py` des six modules quand leurs routes arriveront (issues #7 et suivantes).
- Dette acceptée : PostgreSQL 18 et Python 3.14 minimum.

## Ce que j'ai appris
À compléter par Thomas.
