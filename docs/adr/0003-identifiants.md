# ADR 0003 - Identifiants : UUID v7 en base, préfixe de type dans l'API

- Statut : proposé (décision de conception du 19 décembre 2026, à confirmer en N0 après l'étape 4)
- Date : 2026-12-19
- Niveau : N0
- Versions lues : Saleor vX.Y, Medusa vX.Y (à compléter)
- Élément de travail : AB#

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
À compléter : format des identifiants dans Saleor (identifiants globaux GraphQL) et dans Medusa v2 (identifiants préfixés générés par le framework).

## Décision
À confirmer après l'étape 4.

## Conséquences
- Facile : tri chronologique, pagination par clé, débogage (le type se lit dans l'identifiant), génération côté application sans aller-retour en base.
- Difficile : deux formes à maintenir (base et API) ; toute erreur dans la fonction de conversion touche tous les modules, d'où des tests de propriété sur l'aller-retour.
- Dette acceptée : PostgreSQL 18 et Python 3.14 minimum.

## Ce que j'ai appris
À compléter.
