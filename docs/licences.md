# Politique de licences

Jalonia est distribué sous licence **MIT**. Les dépendances livrées avec
l'application (hors outils de développement) doivent avoir une licence
compatible. La CI le vérifie avec `scripts/check-licenses.sh`.

## Licences autorisées

MIT, BSD (2 et 3 clauses, 0BSD), Apache-2.0, ISC, PSF, MPL-2.0, CC0-1.0,
BlueOak-1.0.0.

## Exceptions documentées

La LGPL est tolérée pour une bibliothèque utilisée **sans modification et en
liaison dynamique**. Chaque exception est listée ici et dans le script.

| Dépendance | Licence | Usage | Justification |
|---|---|---|---|
| `psycopg`, `psycopg-binary` | LGPL-3.0 | Pilote PostgreSQL | Importé comme bibliothèque, non modifié |
| `pillow-heif` (BSD-3) : ses wheels embarquent `libheif` et `libde265` | LGPL-3.0 | Décodage des photos HEIC des téléphones | Bibliothèques partagées, non modifiées |
| `pillow-heif` : ses wheels embarquent aussi l'encodeur `x265` | GPL-2.0 ou ultérieure | **Aucun** : Jalonia ne fait que décoder | Voir ci-dessous |

### Le cas de x265 (GPL)

Les wheels officiels de `pillow-heif` incluent l'encodeur HEVC `x265`, sous
GPL. Jalonia ne l'appelle jamais (il convertit les HEIC en JPEG). Tant que
Jalonia est **installé** sur un serveur à partir des sources, rien n'est
redistribué et la GPL n'impose rien de plus (ce n'est pas l'AGPL).

**Si un jour une image Docker de Jalonia est publiée**, elle redistribuera
`x265` : il faudra alors respecter la GPL pour cette image (mention et accès
aux sources de `x265`), ou construire `libheif` sans encodeur.

L'alternative `pi-heif`, sans encodeur, est abandonnée depuis sa version
1.4.0, dont la `libheif` est vulnérable (CVE-2026-84383, dépassement de
tampon au décodage d'un HEIC piégé). Comme Jalonia décode des fichiers envoyés
par des tiers, on garde `pillow-heif`, maintenu et corrigé.

## Ajouter une dépendance

1. Vérifier sa licence et celle de ses dépendances.
2. Si elle n'est pas dans la liste autorisée, ouvrir une discussion avant de
   l'ajouter. Une exception doit être justifiée ici.
