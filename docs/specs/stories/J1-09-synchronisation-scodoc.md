# Story J1-09 : Client ScoDoc 9 et synchronisation

**Estimation** : M
**Dépendances** : M4 (import CSV, organisation)
**Décision** : `.apmp/decisions/2026-12-11-2026-12-11-synchronisation-scodoc.md`

## Contexte

Le CSV (M4) amorce la base. À Lyon 1, les inscriptions, groupes et parcours vivent dans
ScoDoc 9 : Jalonia les lit, en lecture seule, et ne modifie jamais ScoDoc. Le client est
repris de MonStage GEII (en production avec le ScoDoc de Lyon 1) et passé à httpx.

## Modèle (`apps/integrations`)

| Modèle | Champs | Remarques |
|---|---|---|
| `Connector` | uuid, department, kind (`scodoc`), base_url (`https://…/ScoDoc`), remote_department (acronyme ScoDoc), secret_ref, track_map (JSON), enabled | Unicité (department, kind). Créé dans l'admin Django |
| `SyncRun` | uuid, connector, triggered_by, dry_run, status (`running`, `success`, `failed`), started_at, ended_at, report (JSON) | Une seule synchronisation `running` par connecteur (contrainte partielle) |

**Identifiants** : jamais en base. `secret_ref` = `SCODOC_GEII` → variables d'environnement
`SCODOC_GEII_USERNAME` et `SCODOC_GEII_PASSWORD` (compte d'API en lecture seule, propre à Jalonia).

## Lecture de ScoDoc

1. `POST /api/tokens` (Basic Auth) → jeton ; puis `Authorization: Bearer`. Un 401 redemande un jeton, une fois.
2. `GET /api/departement/<acronyme>/formsemestres_courants`.
3. Pour chaque formsemestre (numéro 1 à 6) : `GET /api/formsemestre/<id>/etudiants/query?etat=I`
   (format court : groupes) et `…/etudiants/long/query?etat=I` (format long : `adresses[]`),
   fusionnés par `id`.

Tout est lu avant d'écrire : une erreur ScoDoc n'écrit rien.

| Donnée Jalonia | Source ScoDoc |
|---|---|
| Année universitaire | `date_debut_iso` (rentrée en août ou après), sinon `date_debut`, sinon `annee_scolaire` |
| Semestre | `semestre_id` ; plusieurs formsemestres de même numéro (un par parcours) → un seul `Semester` |
| Parcours | l'unique entrée de `parcours[]`, sinon un code cité dans le titre ; traduit par `track_map` (ex. `AII` → `ARI`) |
| Groupes | `groups[]` du format court, sauf la partition par défaut (`partition_name` vide) et les groupes `DEM…` ; type TD/TP d'après la partition |
| Étudiant | `code_nip`, `nom`, `prenom` ; e-mail : `email`, `mail`, `email_univ`, `email_universitaire`, `emailetu`, à la racine puis dans `adresses[]` |

## Écriture

La même que l'import CSV (`write_rows` dans `apps/organization/importer.py`) : idempotente,
étudiant retrouvé par son NIP, compte `p<NIP>` sans mot de passe utilisable, inscription par
(étudiant, semestre), source `scodoc`.

- **Étudiant écarté** (NIP invalide, nom ou prénom manquant, e-mail invalide, identifiant pris) :
  signalé dans le rapport, les autres sont écrits.
- **Archivage** : inscriptions de source `scodoc`, dans les semestres synchronisés, dont l'étudiant
  n'est plus inscrit. Jamais un étudiant écarté pour un défaut de sa fiche, ni un semestre que ScoDoc
  renvoie vide (avertissement). Les inscriptions venues d'un CSV ne sont pas archivées par ScoDoc ;
  une inscription CSV retrouvée dans ScoDoc passe à la source `scodoc`.
- **Simulation** : tout est lu et compté, rien n'est écrit.
- **Rapport** (JSON du `SyncRun`) : formsemestres lus, comptes de l'import, étudiants écartés (nom
  et motifs, jamais le NIP), avertissements, erreur éventuelle.
- Une synchronisation `running` depuis plus d'une heure est déclarée interrompue.

## Déclenchement

- Commande : `uv run python manage.py sync_scodoc --departement GEII [--simulation]`.
  À planifier chaque nuit (cron ou timer systemd), par exemple `0 3 * * *`.
- API (directeur des études du département) :
  - `GET /api/v1/connectors/` : connecteurs, présence des identifiants, dernière synchronisation ;
  - `POST /api/v1/connectors/<uuid>/sync/` `{dry_run}` → 202, exécutée en tâche de fond
    (django-tasks, `manage.py db_worker`) ; 409 si une synchronisation tourne ; 400 si désactivé ;
  - `GET /api/v1/sync-runs/?connector=`.
- Front : section « Synchroniser avec ScoDoc » sur la page Étudiants du directeur (rapport de la
  dernière synchronisation, boutons « Simuler » et « Synchroniser », rafraîchie pendant l'exécution).

## Tests

Réponses enregistrées et rendues factices (`tests/integrations/scodoc_data.py`), servies par respx :
client (jeton, Bearer, 401, erreurs sans identifiants), lecture (année, parcours, groupes, e-mail),
synchronisation (création, idempotence, changements, archivage, écartés, simulation, erreurs),
API, commande et tâche.

## À vérifier sur le ScoDoc de Lyon 1

- Obtenir un compte d'API en lecture seule propre à Jalonia.
- Lancer une **simulation**, puis comparer : formes de réponse, noms des partitions (TD, TP),
  codes de parcours et `track_map`, casse des noms.
