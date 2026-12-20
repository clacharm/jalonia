# Story M6 : Traces et bibliothèque (tranche MVP)

**Estimation** : M
**Dépendances** : M2 (stockage des fichiers), M5 (situations)
**Reprend en partie** : story 14 du plan (traces : dépôt, édition, contextualisation, bibliothèque)

## Contexte

La trace est la matière première du PAÉ : une photo, un document, un lien
ou un texte, déposé par l'étudiant **dans une situation** (spécification C4,
D2). Elle porte sa **contextualisation** : qui (seul ou en équipe, ma part),
quand, quoi, où. L'étudiant retrouve toutes ses traces dans sa
**bibliothèque**, quelle que soit la situation.

Le moteur de guides (J3) remplacera la contextualisation simple de la
tranche MVP. La capture mobile hors ligne (J2) réutilisera le dépôt et son
`client_uuid`.

## Modèle (`apps/traces`)

| Modèle | Champs | Remarques |
|---|---|---|
| `Trace` | uuid, owner (étudiant), situation (PROTECT, obligatoire), kind, title, body (texte brut), url, captured_at, context (JSON), context_status, client_uuid, created_at, updated_at, deleted_at | kind déduit du contenu : `photo` (que des images), `document` (au moins un fichier non image), `link`, `text`. Unicité (owner, client_uuid) |
| `TraceFile` | trace, stored_file (PROTECT), order, caption | caption = nom d'origine du fichier, modifiable |

- **Contextualisation** : `context` = `{who, when, what, where}`, textes de
  2 000 caractères au plus. `context_status` vaut `done` quand les quatre
  sont remplis, sinon `to_contextualize`.
- **Suppression douce** : `deleted_at`. Une trace supprimée disparaît de
  partout (API, droits de lecture des fichiers). Supprimer une situation
  qui contient des traces non supprimées est refusé.
- Le texte reste du **texte brut**, affiché tel quel : pas de HTML à
  nettoyer dans la tranche MVP.

## Dépôt

`POST /api/v1/traces/` (multipart) : situation, title, body, url,
client_uuid, files (10 au plus, chacun par `store_upload` : type réel
vérifié, images nettoyées, `JALONIA_MAX_UPLOAD_MB` par fichier, 25 Mo par défaut).

- Seul un **étudiant** dépose, pour lui-même.
- La situation doit être une situation où il peut déposer : l'une de ses
  situations personnelles, ou une situation institutionnelle d'un semestre
  où son inscription est active. Sinon : 403.
- Il faut au moins un texte, un lien ou un fichier.
- **Idempotence** : un second envoi avec le même `client_uuid` renvoie la
  trace déjà créée (200), sans doublon.
- Un fichier refusé (type, taille, image illisible) annule tout le dépôt
  (400, message lisible).

## Modification

`PATCH /api/v1/traces/{uuid}/` (JSON) : title, body, url, situation,
context, et légendes des fichiers. Le propriétaire seul. Changer de
situation suit la même règle qu'au dépôt. `DELETE` : suppression douce.

## Lecture

| Qui | Voit |
|---|---|
| Étudiant | ses traces |
| Directeur des études | les traces des situations de son département |
| Responsable de situation | les traces de **sa** situation |
| Référent PAÉ | les traces des étudiants qu'il suit |

`GET /api/v1/traces/?situation=&kind=&context_status=&student=&q=` (q :
titre ou texte). Les fichiers d'une trace visible sont lisibles par
`/api/v1/files/{sha}` (référent de fichier enregistré).

## Front

- Page d'une situation : formulaire « Déposer une trace » (étudiant) et
  liste des traces visibles de la situation.
- `/bibliotheque` : mes traces, filtres par situation et « à
  contextualiser », vignettes des photos.
- `/traces/{uuid}` : contenu, fichiers (vignettes, téléchargement),
  contextualisation (quatre questions), modification et suppression en deux
  temps.
- Lien « Bibliothèque » dans l'en-tête pour un étudiant.

## Tests

- Modèle : kind déduit, statut de contextualisation, unicité du
  `client_uuid`.
- Dépôt : texte, lien, photo (EXIF retiré), PDF ; fichier refusé (rien
  d'écrit) ; trace vide refusée ; personnel refusé ; situation d'un autre
  étudiant (400, invisible), SAÉ d'un autre semestre ou inscription archivée
  (403) ; idempotence.
- Lecture : matrice propriétaire, autre étudiant, directeur, directeur d'un
  autre département, responsable de la situation et d'une autre, référent
  du groupe et d'un autre groupe ; trace supprimée invisible ; fichiers
  lisibles selon la même matrice.
- Modification : contextualisation, légendes, changement de situation
  permis et refusé, suppression douce ; situation avec traces non
  supprimable.
- Front : dépôt depuis une situation, bibliothèque et filtres,
  contextualisation, suppression.

## Hors périmètre

Capture mobile et file d'envoi hors ligne (J2), traces d'équipe, stations,
traces privées (GEASE, CODEV), moteur de guides (J3), recherche plein texte
PostgreSQL, ajout ou retrait d'un fichier après le dépôt, ménage des
fichiers orphelins.
