# Plan technique — Jalonia (MVP)

> Étape 3 de Speckit. Version de travail du 2026-12-10, à valider.
> Entrées : `docs/specs/01-specification.md` (brief v3),
> `docs/guide/methodes-analyse-reflexive.md`, décisions APMP du 2026-12-10.

## 1. Vue d'ensemble

Jalonia est une application web Django + React, installée **une fois par IUT**
et capable de gérer plusieurs départements. Le serveur Django (DRF) porte
tout le métier : référentiels, situations, traces, PAÉ, évaluation, guides de
réflexion et permissions. Le front React est une PWA servie par Nginx sur le
même domaine que l'API. Il gère la saisie mobile hors ligne et affiche les
modèles de sortie (document, frise, carte mentale…).

Trois principes structurent la conception :

1. **Le contenu est séparé de sa forme.** Le serveur produit un « document
   de portfolio » JSON normalisé, que des moteurs de rendu React mettent en
   forme. Le même document sert à l'écran, au PDF et à l'instantané figé.
2. **Rien de ce qui a été soumis ou évalué n'est modifié.** Les fichiers sont
   stockés une seule fois, sous leur empreinte. Les positionnements et les
   évaluations sont en ajout seul. Les PAÉ finaux sont des instantanés, et
   les guides comme les modèles sont versionnés.
3. **Chaque permission est liée à un périmètre et vérifiée côté serveur.**
   Aucune requête de données n'est construite sans le filtre de périmètre de
   l'utilisateur.

## 2. Architecture

### 2.1 Composants

```text
                 Navigateur / téléphone (PWA React)
                              │ HTTPS, même domaine
                              ▼
┌──────────────────────── Nginx ────────────────────────────┐
│ /            → fichiers statiques du front (SPA + service worker)
│ /api/        → Gunicorn (socket Unix) → Django + DRF
│ /auth/       → Django (django-cas-ng : login / logout / callback)
│ /protected/  → interne : fichiers servis par X-Accel-Redirect
└────────────────────────────────────────────────────────────┘
        │                         │                      │
        ▼                         ▼                      ▼
  PostgreSQL 16+          Worker de tâches         Gotenberg (Chromium,
  (données, file de       (django-tasks,           réseau interne) :
   tâches, recherche      manage.py db_worker)     URL /print/… → PDF
   plein texte FR)               │
                                 ├─► ScoDoc 9 (API REST, lecture seule)
                                 ├─► SMTP de l'université (notifications)
                                 └─► Stockage fichiers (disque ou S3)

Tâches planifiées : timers systemd (ou supercronic dans Docker)
  sync ScoDoc · questionnaires J+30 · relances d'échéances · ménage des fichiers
```

### 2.2 Organisation du dépôt

Elle reprend celle de Pilotage IUT.

```text
jalonia/
├── apps/
│   ├── core/            # User, Department, réglages par département, audit, utilitaires
│   ├── authz/           # backends CAS (puis SAML), RoleAssignment, règles, périmètres
│   ├── referentials/    # Référentiel, Compétence, Niveau, AC, CE, familles, import Orébut
│   ├── organization/    # Année, Semestre, Groupe, Inscription (alimentés par ScoDoc ou CSV)
│   ├── situations/      # Situation, Stage, Session, Équipe, Station, Livrable, Rendu
│   ├── traces/          # StoredFile, Trace, TraceFile, capture mobile
│   ├── reflection/      # Guides de réflexion (versionnés), Réponses, protocoles collectifs
│   ├── pae/             # PAÉ, Preuve, Positionnement, Évaluation d'AC, Axe, Commentaire
│   ├── assessment/      # Échéance, PAÉ final, instantané, Jury, évaluation du PAÉ final
│   ├── outputs/         # Modèles de sortie, mises en page, document de portfolio, PDF
│   ├── presentation/    # Portfolio de présentation, liens de partage (SHOULD)
│   ├── surveys/         # Questionnaires, import GIFT, réponses (SHOULD)
│   ├── integrations/    # Connecteurs ScoDoc 9, CSV (puis Apogée/Pégase, LTI)
│   └── notifications/   # Notifications dans l'application et par courriel
├── config/settings/{base,dev,prod,test}.py
├── frontend/            # React 19 + Vite (src/{components,pages,hooks,stores,lib})
├── docker/              # Dockerfiles, compose de référence, nginx.conf
├── docs/                # specs, guide, installation (DSI), API
├── tests/               # pytest (unitaires, intégration, permissions)
├── deploy.sh            # installation directe (Lyon 1)
└── LICENSE              # MIT
```

### 2.3 Intégration avec l'existant

- Le **backend CAS** reprend celui de Pilotage IUT
  (`apps/authz/backends/cas.py`) : recherche du compte existant, pas de
  création de compte pour un inconnu, et le CAS de Lyon 1 transmet `name`
  (ni `sn` ni `givenName`). Dans Jalonia, seul un utilisateur déjà connu de
  l'instance (importé de ScoDoc, du CSV, ou créé par un administrateur) est
  rattaché à sa session.
- Le **client ScoDoc 9** est repris de MonStage GEII
  (`apps/imports/services/scodoc/`), du même auteur, et adapté à httpx. Ce
  client est déjà en production avec le ScoDoc de Lyon 1 (voir § 9).
- Le **rattachement CAS → étudiant** reprend la règle de MonStage : un
  identifiant CAS étudiant de Lyon 1 a la forme `p` suivi du numéro
  étudiant, qui est le code NIP de ScoDoc.
- Ports de développement : back **8030**, front **5175**, PostgreSQL local
  (base `jalonia`).

### 2.4 Révision d'un choix : le rendu PDF

Le brief demande un PDF **identique à l'écran**, y compris pour la carte
mentale et la frise. WeasyPrint ne sait pas reproduire ces vues : elles sont
dessinées en JavaScript et SVG. **Je propose de le remplacer par Gotenberg**,
un service Docker sous licence MIT qui pilote Chromium sans interface :

- Le front expose des routes d'impression `/print/…`. Elles affichent le
  document de portfolio avec les mêmes moteurs de rendu qu'à l'écran.
- Le worker demande à Gotenberg de convertir cette URL en PDF, sur le réseau
  interne. L'accès passe par un jeton signé à usage unique, valable
  60 secondes.
- Contrepartie : un conteneur de plus, assez lourd (environ 1 Go d'image et
  de la mémoire pendant le rendu). En installation directe sans Docker, on
  installe Gotenberg ou Chromium en service systemd.

**Validé le 2026-12-10** : Gotenberg remplace WeasyPrint.

## 3. Modèle de données

Conventions : toutes les entités visibles par les utilisateurs ont un **UUID**
comme clé primaire (pas d'identifiants que l'on peut énumérer). Les tables
d'historique sont en ajout seul. Les horodatages sont en UTC et affichés en
heure de Paris. Le JSONB est réservé aux structures souples (guides, mises en
page, instantanés, réglages), toujours validé par un schéma (pydantic) côté
service.

### 3.1 `core` et `authz`

| Modèle | Champs principaux | Contraintes et remarques |
|---|---|---|
| `User` (modèle personnalisé, dès la migration 0001) | uuid, username (CAS), email, first_name, last_name, student_number (code NIP), is_active | Index unique sur username et sur student_number (si non nul) |
| `Department` | uuid, code (ex. GEII), name, settings (JSONB) | settings : échelles, règle d'axes, note du jury (activée, barème, coefficient), quotas de fichiers, étayage |
| `RoleAssignment` | user, role, department, scope_semester?, scope_group?, scope_situation?, scope_competence?, scope_jury?, valid_from, valid_to | role ∈ {admin, director, situation_lead, competence_lead, pae_referent, ppp_teacher, academic_tutor, animator, jury_member}. Une contrainte CHECK vérifie que chaque rôle a les bons champs de périmètre |

### 3.2 `referentials`

| Modèle | Champs principaux | Remarques |
|---|---|---|
| `Referential` | uuid, specialty (GEII…), pn_version (2022, 2027), source (orebut, scodoc, manual), imported_at, checksum | Unicité (specialty, pn_version) |
| `Pathway` (parcours) | referential, code (ESE, EGE, ARI), name | |
| `Competence` | referential, code, name, short_name (Concevoir…), order, pathways (M2M ; aucun = compétence commune) | |
| `Level` | competence, number (1-3), title, borrowed_from (FK Level, nullable) | `borrowed_from` signale un intitulé emprunté au PN 2022 |
| `LearningOutcome` (AC) | level, code (AC11.01), label, order | Unicité (referential, code) |
| `EssentialComponent` (CE) | competence, code, label, borrowed_from? | |
| `SituationFamily` | competence, code, label | Familles de situations professionnelles |

### 3.3 `organization`

| Modèle | Champs principaux | Remarques |
|---|---|---|
| `AcademicYear` | label (2027-2028), start, end | |
| `Semester` | department, year, number (1-6), pathway?, referential, scodoc_formsemestre_id?, start, end | Le référentiel est rattaché à la promotion |
| `Group` | semester, kind (TD, TP, autre), name, scodoc_group_id? | |
| `Enrollment` | student, semester, pathway?, groups (M2M), status (active, archived), source (scodoc, csv) | Un étudiant désinscrit est archivé, jamais supprimé |

### 3.4 `situations`

| Modèle | Champs principaux | Remarques |
|---|---|---|
| `Situation` | uuid, department, kind, origin (institutional, personal), owner (étudiant, si personnelle), semester?, title, description, starts_on, ends_on, targeted_outcomes (M2M AC), situation_family?, reflection_guide? (guide « à chaud » associé), collective_protocol? (GEASE ou CODEV), created_by | kind ∈ {sae, internship, apprenticeship, serious_game, session, project, practice_analysis, personal}. Une situation personnelle a un `owner`, une institutionnelle n'en a pas (CHECK) |
| `WorkPlacement` (stage ou alternance) | situation (1-1), company, company_tutor_name, company_tutor_email, mission, academic_tutor (User) | |
| `Session` | situation, starts_at, ends_at, room, animators (M2M) | |
| `Station` | situation, order, label | Étapes d'un jeu |
| `Team` | situation, session?, name, members (M2M) | Génération automatique à partir des groupes de TD |
| `Deliverable` | situation, title, instructions, due_at, is_team | |
| `Submission` | deliverable, student? ou team?, trace, submitted_at, is_late | Exactement un des deux, student ou team (CHECK) |
| `SessionParticipation` | session, user, role (animator, narrator, client, observer, participant, consultant) | Pour les séances GEASE et CODEV |

### 3.5 `traces`

| Modèle | Champs principaux | Remarques |
|---|---|---|
| `StoredFile` | sha256 (PK), size, mime, original_name, storage_key, width?, height?, created_at | **Stockage par empreinte** : un fichier n'est stocké qu'une fois. Images normalisées (HEIC converti en JPEG, EXIF supprimés). Supprimé seulement par le ménage, s'il n'est plus référencé |
| `Trace` | uuid, owner (étudiant), situation, kind (photo, document, link, text, reflective), title, body (HTML nettoyé), captured_at, station?, team_origin? (Team), client_uuid (idempotence), context_status (to_contextualize, done), deleted_at? | Une trace a toujours une situation (NOT NULL). Une trace d'équipe = une `Trace` par membre, avec les mêmes `StoredFile` |
| `TraceFile` | trace, stored_file (PROTECT), order, caption | |
| `Thumbnail` | stored_file, size, storage_key | Générée par une tâche de fond |

La contextualisation (qui, quand, quoi, où, ma part) est une
`GuideResponse` du moment « contextualiser », rattachée à la trace (§ 3.6).

### 3.6 `reflection` : moteur de guides

| Modèle | Champs principaux | Remarques |
|---|---|---|
| `ReflectionGuide` | uuid, department? (null = guide livré par défaut), moment, method, name, is_active | moment ∈ {hot, contextualize, prove, practice_analysis, final_synthesis, action_plan, collective_takeaway}. method ∈ {gibbs, five_whys, ishikawa, qqoqccp, retex, critical_incident, alact, gease, codev, custom} |
| `GuideVersion` | guide, number, published_at, schema (JSONB) | `schema` : étapes → questions {id, type, label, help, required, options, repeat_min, repeat_max, required_from_semester}. **Immuable une fois publiée** |
| `GuideResponse` | uuid, guide_version, author, target_type, target_id, answers (JSONB {question_id: valeur}), status (draft, complete), updated_at | Les réponses gardent la version : le texte des questions reste celui de la version. Validation par type (texte, chaîne répétable, choix, tableau, lien vers une trace) |
| `CollectiveProtocol` | code (gease, codev), version, phases (JSONB : ordre, nom, durée, consignes), roles, rules, takeaway_guides (rôle → guide) | Données livrées à l'installation, modifiables par l'administrateur |

Types de questions : `text`, `rich_text`, `repeatable_chain` (5 Pourquoi :
liste ordonnée {question, réponse} et index de la cause racine), `choice` (5M,
champs GEASE), `table` (prévu / réalisé / écart), `trace_link`.

La cible (`target_type`) est l'un des objets suivants : `trace` pour
contextualiser, `proof` pour prouver, `situation` pour le moment à chaud,
`final_portfolio` pour la synthèse, `axis` pour le plan d'action. L'analyse
de pratique est une `Trace` de type `reflective`, avec sa réponse.

### 3.7 `pae`

| Modèle | Champs principaux | Remarques |
|---|---|---|
| `Portfolio` (PAÉ) | uuid, student, competence | Unicité (student, competence). Créé à l'ouverture de la compétence dans le semestre |
| `Proof` | uuid, portfolio, trace (PROTECT), outcomes (M2M AC), status (incomplete, complete, to_revise), order | La preuve **référence** la trace. L'analyse « prouver » est une `GuideResponse` (moment prove). Une trace peut avoir plusieurs `Proof` |
| `Positioning` | student, outcome, value, created_at | **Ajout seul.** La valeur courante est la dernière ligne. Index (student, outcome, created_at) |
| `OutcomeAssessment` | uuid, student, outcome, assessor, level (nacq, in_progress, acquired, exceeded), comment, situation?, proof?, published_at?, created_at | **Ajout seul.** AC validé quand le dernier niveau publié est acquired ou exceeded |
| `ImprovementAxis` | uuid, outcome_assessment? ou criterion_assessment?, text, status (open, addressed), addressed_by_proof?, addressed_at? | Nombre d'axes vérifié par le service selon le niveau et la règle du département |
| `Comment` | uuid, author, target_type, target_id, question_id?, body, requests_revision, resolved_at? | `question_id` permet de commenter une question précise d'une réponse |

### 3.8 `assessment` : PAÉ final et jury

| Modèle | Champs principaux | Remarques |
|---|---|---|
| `Deadline` (échéance) | uuid, department, semester, competence?, level?, kind (s1_approach, level_demonstration), opens_at, due_at, allowed_templates (M2M versions de modèles), imposed_template? | Crée un `FinalPortfolio` par étudiant concerné |
| `FinalPortfolio` | uuid, portfolio, deadline, status (draft, submitted, frozen, under_review, published), template_version, submitted_at, frozen_at, snapshot (JSONB), snapshot_sha256 | Unicité (portfolio, deadline). Passage à frozen **unique et transactionnel** (`select_for_update`) |
| `FinalPortfolioItem` | final_portfolio, proof, order | Sélection modifiable tant que le statut est draft |
| `SnapshotFile` | final_portfolio, stored_file (PROTECT) | Les fichiers de l'instantané ne sont jamais supprimés par le ménage |
| `Jury` | uuid, deadline, name, members (M2M User) | |
| `JuryAssignment` | jury, final_portfolio | |
| `FinalAssessment` | uuid, final_portfolio, jury, decision (A, NA, null en S1), grade (decimal?, si activée), text, published_at? | En S1, c'est l'appropriation de la démarche : pas de décision de niveau (CHECK selon le type d'échéance) |
| `CriterionAssessment` | final_assessment, criterion (result, approach, justification, critical_review, adaptability), level | Les axes passent par `ImprovementAxis` |

### 3.9 `outputs` : modèles de sortie

| Modèle | Champs principaux | Remarques |
|---|---|---|
| `OutputTemplate` | code (guided, free, timeline, mindmap, matrix, slides, composite), department?, name | |
| `TemplateVersion` | template, number, config (JSONB : sections de la trame guidée, options), renderer (ex. `guided@1`) | Immuable une fois publiée. Le front garde un moteur de rendu par `code@version` |
| `Layout` | owner_type (final_portfolio, presentation), owner_id, template_version, layout (JSONB : blocs du document libre, positions sur la carte mentale, ordre) | Une mise en page par modèle : changer de modèle ne perd rien |

**Document de portfolio** : c'est la structure JSON que produit
`build_portfolio_document()`. Elle contient l'étudiant, la compétence, le
niveau, les preuves (trace, fichiers, contextualisation, analyse « prouver »,
AC), les positionnements, les évaluations, la synthèse, le modèle et la mise
en page. La vue en direct, l'instantané et le PDF utilisent **la même
structure**. Elle a un numéro de version (`document_schema: 1`).

### 3.10 Autres applications

| App | Modèles | Priorité |
|---|---|---|
| `presentation` | PresentationPortfolio (student, title, items → Proof et texte reformulé), ShareLink (token_hash, expires_at, revoked_at, views) | SHOULD |
| `surveys` | Questionnaire (situation, kind : pre, post, j30, satisfaction, opens_at, closes_at), Question (type : mcq, truefalse, short, numeric, likert, source_gift), Choice, Response, Answer | SHOULD (prêt pour le jeu de fin de S1 2027) |
| `integrations` | Connector (department, kind : scodoc, csv, apogee, config, secret_ref → variable d'environnement), SyncRun (connector, started_at, ended_at, status, report JSONB) | MUST (ScoDoc, CSV) |
| `notifications` | Notification (user, kind, payload, read_at), préférences d'envoi par courriel | SHOULD |

## 4. Permissions (`authz`)

**Modèle.** Les rôles viennent de `RoleAssignment`, limités à un périmètre.
L'étudiant n'a pas de rôle : il est propriétaire de ses objets. Les règles
sont écrites en prédicats **django-rules**. La visibilité passe par des
**fonctions de périmètre** que toutes les vues utilisent :

```python
def visible_traces(user: User) -> QuerySet[Trace]: ...
def visible_proofs(user: User) -> QuerySet[Proof]: ...
def visible_final_portfolios(user: User) -> QuerySet[FinalPortfolio]: ...
def can_assess_outcome(user: User, student: User, outcome: LearningOutcome) -> bool: ...
```

| Qui | Voit | Peut |
|---|---|---|
| Étudiant | Ses situations, traces, PAÉ, évaluations publiées, axes | Tout créer et modifier sur ses objets non figés |
| Responsable de situation | Traces déposées dans **sa** situation et preuves qui en sont issues, rendus | Évaluer les AC visés par sa situation, commenter |
| Responsable de compétence | PAÉ de la compétence pour son périmètre (semestre, groupe) | Évaluer les AC de la compétence, commenter |
| Référent PAÉ | PAÉ, traces et situations personnelles de **ses** étudiants (sauf traces privées issues d'un GEASE ou CODEV) | Commenter, demander une reprise, évaluer la démarche en S1 |
| Membre de jury | **Uniquement** les PAÉ finaux qui lui sont affectés (instantané) | Évaluer, publier |
| Animateur (y compris étudiant) | État des dépôts (oui ou non) par équipe et par station dans sa session | Rien d'autre |
| Directeur des études | Tout le département en lecture | Configurer, affecter, constituer les jurys |
| Administrateur | Configuration de l'instance, connecteurs | Pas d'accès au contenu des PAÉ sans rôle pédagogique |

Les traces privées (issues d'un GEASE ou d'un CODEV) ne sont visibles que de
leur auteur, jusqu'à ce qu'il les utilise dans une preuve.

**Garde-fous techniques.**
- Classe de base `ScopedViewSet` : `get_queryset()` appelle obligatoirement
  la fonction de périmètre. Un test vérifie que **toutes** les vues de l'API
  en héritent.
- Les fichiers passent par `/api/v1/files/<sha>/` : la vue vérifie qu'au
  moins une trace ou un instantané visible référence le fichier, puis renvoie
  un `X-Accel-Redirect` vers `/protected/`.
- Une **matrice de tests de permissions** (rôle × objet × action), avec 100 %
  de couverture sur `apps/authz`.
- django-auditlog journalise les accès en lecture aux PAÉ par un utilisateur
  autre que l'étudiant, ainsi que toutes les évaluations.

## 5. Fichiers, photos et instantanés

- **Envoi** : `POST /api/v1/capture/` (multipart : situation, station,
  `client_uuid`, fichier). Une seule requête crée le `StoredFile` et la
  `Trace`. `client_uuid` rend l'appel **idempotent** : un renvoi ne crée pas
  de doublon.
- **Côté client** : photo compressée (environ 2 000 px, JPEG 0,8) avant
  l'envoi. File d'attente dans IndexedDB, relancée au retour du réseau et à
  l'ouverture de l'application (Background Sync n'existe pas sur iOS).
- **Côté serveur** : contrôle du type réel du fichier, taille maximale par
  département, conversion HEIC → JPEG (pillow-heif), **suppression des EXIF
  (dont le GPS)**, calcul du SHA-256, vignettes en tâche de fond.
- **Nginx** : `client_max_body_size` ajusté. Le corps des requêtes est
  bufférisé par Nginx, donc Gunicorn n'est pas bloqué par les téléphones
  lents.
- **Instantané** : à la soumission, une transaction appelle
  `build_portfolio_document()`, enregistre le JSON dans `snapshot`, calcule
  son empreinte et crée les `SnapshotFile`. Ensuite, toute modification du
  PAÉ final est refusée par le service et par un garde au niveau du modèle.

## 6. API (`/api/v1/`, documentée par drf-spectacular)

| Domaine | Points d'entrée principaux |
|---|---|
| Session | `GET /me` (profil, rôles, départements) ; connexion par `/auth/login` (CAS) |
| Référentiels | `GET /referentials`, `GET /referentials/{id}` (arbre complet) ; `POST /referentials/import` (admin, fichier Orébut) |
| Organisation | `GET /semesters`, `GET /semesters/{id}/students` ; `POST /imports/csv` ; `POST /connectors/{id}/sync`, `GET /sync-runs` |
| Situations | `GET/POST /situations` (filtres : kind, origin, semester) ; `GET/PATCH/DELETE /situations/{id}` ; `/situations/{id}/sessions`, `/teams`, `/stations`, `/deliverables` ; `POST /situations/{id}/teams/generate` |
| Traces | `GET /traces` (bibliothèque : situation, date, AC, utilisée ou non, à contextualiser ; recherche plein texte) ; `POST /capture` ; `GET/PATCH/DELETE /traces/{id}` ; `GET /files/{sha}` |
| Réflexion | `GET /guides?moment=&method=` ; `GET /guides/{id}/versions/{n}` ; `PUT /responses/{target_type}/{target_id}/{guide}` ; admin : `POST /guides`, `POST /guides/{id}/publish` |
| Séances collectives | `GET /sessions/{id}/protocol` (mode animateur) ; `POST /sessions/{id}/participants` ; `POST /sessions/{id}/close` (crée les traces privées) |
| PAÉ | `GET /portfolios` ; `GET /portfolios/{id}` (vue de progression) ; `POST /portfolios/{id}/proofs` ; `PATCH/DELETE /proofs/{id}` ; `POST /positionings` ; `GET /axes?status=open` |
| Évaluation d'AC | `POST /outcome-assessments` (avec les axes) ; `GET /assessment-grid?situation=` ; `POST /outcome-assessments/bulk` (grille) ; `POST /outcome-assessments/{id}/publish` |
| Commentaires | `GET/POST /comments?target_type=&target_id=` ; `POST /comments/{id}/resolve` |
| PAÉ final | `GET /deadlines` ; `GET/PATCH /final-portfolios/{id}` (sélection, ordre, modèle, mise en page) ; `POST /final-portfolios/{id}/submit` ; `GET /final-portfolios/{id}/document` (document normalisé) ; `POST /final-portfolios/{id}/pdf` (tâche) |
| Jury | `GET/POST /juries`, `POST /juries/{id}/assign` ; `GET /jury/queue` ; `POST /final-assessments`, `POST /final-assessments/{id}/publish` |
| Modèles de sortie | `GET /output-templates` ; admin : `POST /output-templates/{id}/versions` |
| Suivi | `GET /dashboards/referent` ; `GET /dashboards/department` ; `GET /indicators/regularity` |
| Questionnaires | `GET/POST /questionnaires` ; `POST /questionnaires/import-gift` ; `POST /questionnaires/{id}/responses` |
| Export | `POST /exports/archive` (tâche, archive ZIP + JSON) ; `GET /exports/{id}` |

**Sérialiseurs à surveiller** : `OutcomeAssessmentSerializer` vérifie le
nombre d'axes selon le niveau, avec la règle du département.
`GuideResponseSerializer` vérifie les réponses contre le schéma de la version.
`FinalPortfolioSerializer` refuse toute écriture si le statut est au-delà de
draft.

## 7. Services (couche métier, testée hors HTTP)

```python
# referentials/services/orebut.py
def import_orebut(xml_bytes: bytes, *, specialty: str, pn_version: str) -> Referential:
    """Importe un référentiel Orébut de façon atomique ; lève ImportError_ si le fichier est invalide."""

# integrations/scodoc/client.py
class ScoDocClient:
    def list_formsemestres(self, year: int, dept: str) -> list[FormSemestreDTO]: ...
    def list_students(self, formsemestre_id: int) -> list[StudentDTO]: ...
    def list_partitions(self, formsemestre_id: int) -> list[PartitionDTO]: ...
# integrations/services/sync.py
def sync_department(connector: Connector) -> SyncRun:
    """Synchronisation idempotente ; archive les désinscrits ; produit un rapport."""

# traces/services/capture.py
def capture_trace(student: User, situation: Situation, upload: UploadedFile,
                  *, client_uuid: UUID, station: Station | None) -> Trace: ...
def share_team_trace(trace: Trace, team: Team) -> list[Trace]: ...

# reflection/services/guides.py
def validate_answers(version: GuideVersion, answers: dict, *, semester: int) -> list[ValidationIssue]: ...
def publish_guide(guide: ReflectionGuide, schema: dict) -> GuideVersion: ...
def close_collective_session(session: Session) -> list[Trace]:
    """Crée les traces privées de chaque participant ; n'enregistre aucun échange."""

# pae/services/assessment.py
def assess_outcome(assessor: User, student: User, outcome: LearningOutcome, level: Level_,
                   axes: list[str], *, situation: Situation | None, comment: str = "") -> OutcomeAssessment: ...
def outcome_status(student: User, outcome: LearningOutcome) -> OutcomeStatus: ...

# assessment/services/final.py
def submit_final_portfolio(fp: FinalPortfolio, *, by: User) -> FinalPortfolio:
    """Vérifie la complétude, construit l'instantané, fige (transactionnel, idempotent)."""
def freeze_overdue(deadline: Deadline) -> int: ...
def assess_final(fp: FinalPortfolio, jury: Jury, criteria: dict[Criterion, CriterionInput],
                 decision: Decision | None, grade: Decimal | None, text: str) -> FinalAssessment: ...

# outputs/services/document.py
def build_portfolio_document(fp: FinalPortfolio | Portfolio) -> PortfolioDocument: ...
def render_pdf(fp: FinalPortfolio) -> StoredFile:  # tâche de fond, via Gotenberg
```

## 8. Front

### 8.1 Pages

| Espace | Pages |
|---|---|
| Étudiant | Accueil (progression par compétence, axes ouverts, échéances) · Situations (liste, création d'une situation personnelle ou d'un stage) · Situation (traces, livrables, guide à chaud) · **Bibliothèque** · PAÉ d'une compétence (preuves, positionnements, évaluations, commentaires) · **Éditeur de PAÉ final** (sélection, synthèse guidée, choix du modèle, aperçu) · Analyses de pratique · Questionnaires |
| Saisie mobile | `/capture` : choix de la situation et de la station, prise de photo, file d'envoi visible (« 3 envois en attente ») |
| Enseignant | Mes situations · **Grille d'évaluation** (étudiants × AC, axes réutilisables) · Suivi référent · File du jury · Mode animateur (jeu : état des dépôts ; GEASE et CODEV : phases et minuteur, plein écran) |
| Direction / admin | Référentiels · Département (échelles, axes, note, échéances, guides, modèles) · Rôles et jurys · Connecteurs et synchronisations · Indicateurs |
| Impression | `/print/final/:id`, `/print/presentation/:id` : rendu sans interface, pour Gotenberg |

### 8.2 Briques

- Client API et hooks TanStack Query **générés par orval** depuis l'OpenAPI.
  Le front n'a pas d'appel HTTP écrit à la main hors de `src/lib/api`.
- Composants : **React Aria Components** + Tailwind 4. Formulaires : React
  Hook Form + Zod.
- **Formulaires de guides** : un composant `GuideForm` génère le formulaire
  à partir du schéma de la version (texte, chaîne répétable, choix,
  tableau, lien vers une trace).
- **Moteurs de rendu des modèles** : un registre `renderers['guided@1']`,
  etc., qui reçoivent tous le même `PortfolioDocument` :
  - document libre : blocs réorganisables (dnd-kit) ;
  - carte mentale : **@xyflow/react** (React Flow, MIT), avec une liste
    structurée équivalente pour l'accessibilité ;
  - frise : SVG maison ;
  - matrice : tableau HTML.
- Texte riche : **TipTap** (sous-ensemble limité : titres, listes, gras,
  liens, formules simples).
- PWA : **vite-plugin-pwa** (service worker, mise en cache de l'application),
  file d'envoi dans IndexedDB (`idb-keyval`).
- Erreur 401 : redirection vers `/auth/login?next=…`. Axios est configuré
  pour le CSRF (`xsrfCookieName` / `xsrfHeaderName`).

## 9. Intégrations

| Intégration | Approche | Points à valider |
|---|---|---|
| **CAS** (MUST) | django-cas-ng 5, backend repris de Pilotage IUT et de MonStage, sans `CASMiddleware`. Un identifiant étudiant de la forme `^p\d+$` donne le **code NIP** (le chiffre sans le `p`). Le personnel est rattaché par identifiant CAS, puis par e-mail | Règle validée à Lyon 1 (MonStage) ; à rendre configurable pour les autres universités |
| **ScoDoc 9** (MUST) | Client repris de MonStage. Jeton obtenu par `POST {base}/api/tokens` en Basic Auth, puis `Authorization: Bearer`. Points d'entrée utilisés : `/api/departement/{acr}/formsemestres_courants`, `/api/departement/{acr}/formsemestres`, `/api/formsemestre/{id}/etudiants` (format court : **contient les groupes**) et `/etudiants/long` (format long : **contient les e-mails**, dans `adresses[]`), `/api/etudiant/nip/{nip}`. Particularités reprises : fusion des formats court et long, clés d'e-mail variables selon la version, parcours lu dans le formsemestre (s'il n'y en a qu'un) ou déduit du titre. Tests avec des réponses enregistrées (respx) | Compte d'API en lecture seule dédié à Jalonia (ne pas réutiliser celui de MonStage) ; lecture des partitions par `/api/formsemestre/{id}/partitions` ; lecture du référentiel de compétences depuis ScoDoc |
| **Orébut** (MUST) | Import XML (defusedxml), validé puis importé dans une seule transaction ; emprunts entre versions de PN | **Obtenir un export réel** (GEII PN 2022, puis 2027) comme jeu de test |
| **CSV** (MUST) | Modèle de fichier documenté, aperçu avant import, rapport | — |
| Moodle LTI 1.3 (SHOULD) | PyLTI1p3 : lancement depuis un cours vers une situation | Inscription de l'outil côté Moodle de Lyon 1 |
| Renater SAML (COULD) | djangosaml2, deuxième backend | Adhésion de l'instance à la fédération |
| Apogée / Pégase (SHOULD / COULD) | Connecteur fichier, puis API Pégase | — |

## 10. Tâches de fond

Les tâches de fond reposent sur **django-tasks**, avec stockage en base
PostgreSQL et un worker (`manage.py db_worker`) géré par systemd ou dans son
propre conteneur.

| Tâche | Déclenchement |
|---|---|
| Vignettes et normalisation des images | Après chaque envoi |
| Génération des PDF (Gotenberg) | À la demande, et à la publication d'une évaluation |
| Archive d'export RGPD | À la demande |
| Synchronisation ScoDoc | Planifiée (chaque nuit) et à la demande |
| Gel des PAÉ finaux à l'échéance | Planifiée (toutes les 15 min) |
| Questionnaires J+30, relances d'échéances | Planifiée (chaque jour) |
| Ménage des fichiers non référencés | Planifiée (chaque semaine, après 30 jours de délai) |

## 11. Ordre des migrations

1. `core 0001` : `User` personnalisé (**avant toute autre migration**),
   `Department`.
2. `authz` : `RoleAssignment`.
3. `referentials`.
4. `organization`.
5. `situations`.
6. `traces`.
7. `reflection`, puis `pae`.
8. `outputs`, puis `assessment`.
9. `surveys`, `presentation`, `integrations`, `notifications`.
10. Migrations de données : guides par défaut (6 moments, Gibbs,
    5 Pourquoi…), protocoles GEASE et CODEV, modèles de sortie « guidé » et
    « libre », réglages par défaut d'un département.

## 12. Stratégie de test

| Niveau | Contenu |
|---|---|
| Unitaires (`unit`) | Règle d'axes, statut d'un AC, validation des réponses (chaque type de question, étayage dégressif), parseur Orébut, parseur GIFT, `build_portfolio_document`, normalisation des images (EXIF supprimés) |
| Intégration (`integration`, `api`) | Parcours API complets : capture → contextualisation → preuve → PAÉ final → soumission → jury → publication ; synchronisation ScoDoc (réponses enregistrées) ; import CSV |
| Sécurité (`security`) | **Matrice de permissions** rôle × objet × action ; test « toutes les vues sont filtrées par périmètre » ; fichiers inaccessibles hors périmètre ; traces GEASE et CODEV privées ; jury limité à ses PAÉ ; texte riche nettoyé (XSS) ; liens de partage révoqués ou expirés |
| Front | Vitest + Testing Library (GuideForm, moteurs de rendu, file d'envoi) |
| Bout en bout | Playwright : saisie mobile avec coupure réseau puis reprise ; construction d'un PAÉ ; jury ; **axe-core** sur toutes les pages (RGAA AA) |
| Charge (`slow`, hors CI) | Locust : 100 envois de photos simultanés (scénario du jeu) sur l'environnement de recette |

**Cas critiques.**
- Double soumission concurrente d'un PAÉ final : un seul gel.
- Trace supprimée alors qu'elle est utilisée dans un PAÉ final figé :
  l'instantané reste intact.
- Modification d'un guide alors que des réponses sont en cours : elles
  restent sur l'ancienne version.
- Un étudiant change de groupe en cours d'année : le périmètre de son
  référent change, et l'historique reste.
- Renvoi d'une même capture (même `client_uuid`) : aucun doublon.
- Un AC évalué « acquis » puis « en cours » : le dernier état fait foi.

Exécution : `uv run pytest -n 4 --cov --cov-report=term-missing
--cov-branch`, avec au plus 4 jobs en parallèle. Couverture visée : ≥ 80 %
au global, 100 % sur `authz` et sur les invariants (gel, axes,
idempotence).

## 13. Environnements, CI et distribution

- **Développement** : `uv run python manage.py runserver 8030`, Vite sur 5175
  (proxy `/api` et `/auth`), PostgreSQL local ; Gotenberg par
  `docker run` si l'on travaille sur les PDF.
- **Forge** : **GitHub public** (`jalonia`), avec GitHub Actions pour la CI,
  dès le premier commit.
- **CI** : ruff, ruff format, mypy (django-stubs), bandit, pytest (avec
  PostgreSQL en service), ESLint, `tsc --noEmit`, Vitest, build, Playwright
  (smoke), vérification des licences des dépendances (Python et npm), et
  vérification que l'OpenAPI générée est à jour.
- **Tests et démonstration** : Docker Compose sur le poste de développement
  (nginx, app, worker, postgres, gotenberg), avec des données de
  démonstration. C'est aussi l'environnement des recettes avec les collègues
  et du test de charge.
- **Production Lyon 1** : sur la **VM de Lyon 1 qui héberge déjà Elexia,
  Pilotage et MonStage**, avec `deploy.sh` comme pour ces outils : Gunicorn
  par socket Unix, Nginx partagé (un nouveau `server` ou chemin), worker et
  timers systemd, Gotenberg en conteneur limité en mémoire. À vérifier avant
  le jalon J5 : RAM et disque disponibles (photos), version de PostgreSQL sur
  la VM (ou une instance dédiée), nom de domaine et certificat, et
  sauvegardes. Pas de ressources partagées avec les autres outils hors
  Nginx : base, utilisateur système et répertoire de fichiers propres.
- **Distribution** : `docker/compose.yml` (nginx, app, worker, postgres,
  gotenberg), `docs/installation.md` pour les DSI, `.env.example` complet,
  publication des versions (semver, CHANGELOG).

## 14. Risques

| Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|
| Référentiel PN 2027 pas disponible à temps, ou format Orébut différent de ce qui est prévu | Moyenne | Élevé | Récupérer un export réel au plus vite ; prévoir l'emprunt PN 2022 et la saisie manuelle de secours |
| Correspondance identifiant CAS ↔ étudiant propre à Lyon 1 (`p` + NIP) | Faible à Lyon 1, moyenne ailleurs | Moyen | Règle reprise de MonStage ; règle configurable (expression régulière, ou attribut CAS ou SAML) pour les autres universités ; écran de rattachement manuel |
| Fuite de données entre périmètres | Faible | Très élevé | `ScopedViewSet` obligatoire, matrice de tests, revue sécurité à chaque jalon |
| Réseau des salles insuffisant pendant le jeu (100 envois) | Moyenne | Moyen | File d'envoi hors ligne, compression côté client, test de charge, essai en salle avant le jeu |
| Limites des PWA sur iOS (pas de Background Sync, stockage effacé) | Moyenne | Moyen | Relance à l'ouverture, indicateur visible des envois en attente, tests sur iPhone |
| Le rendu PDF des modèles graphiques est coûteux ou instable | Moyenne | Moyen | Gotenberg isolé, limite de concurrence, PDF à la demande et mis en cache |
| Compatibilité des anciens moteurs de rendu avec des instantanés anciens | Moyenne | Moyen | Moteurs de rendu versionnés (`code@version`), conservés ; tests de non-régression sur des instantanés de référence |
| Licences des dépendances (pillow-heif embarque libheif en LGPL) | Faible | Moyen | Contrôle de licences dans la CI, liste dans `docs/licences.md` ; la LGPL en liaison dynamique reste compatible |
| Périmètre trop large pour la rentrée 2027 (un seul développeur) | Élevée | Élevé | Jalons stricts ; MUST seulement avant le pilote ; SHOULD planifiés en S1 2027-2028 |
| Adoption par les collègues (habitudes Moodle ou Karuta) | Moyenne | Élevé | Recette avec 3 à 5 collègues dès le jalon 4 ; guides par défaut prêts à l'emploi ; lien avec le jeu « Verrouillé ! » |
| RGPD : photos d'autres étudiants, durée de conservation | Moyenne | Moyen | Consigne, retrait ou floutage, fiche registre avec le DPO avant le pilote |

## 15. Jalons et stories suggérées

Objectif : **pilote GEII à la rentrée 2027**, avec les fonctions MUST. Les
fonctions SHOULD nécessaires au jeu de fin de S1 (questionnaires, vue
animateur) arrivent avant novembre 2027.

| Jalon | Période visée | Contenu |
|---|---|---|
| J0 Socle | déc. 2026 – janv. 2027 | Dépôt, CI, CAS, permissions, stockage |
| J1 Référentiel et organisation | févr. 2027 | Orébut, ScoDoc, CSV, rôles |
| J2 Situations et traces | mars – avr. 2027 | Situations, bibliothèque, capture mobile |
| J3 Réflexivité et PAÉ | avr. – mai 2027 | Moteur de guides, preuves, évaluation des AC |
| J4 PAÉ final et jury | mai – juin 2027 | Instantané, modèles guidé et libre, PDF, jury |
| J5 Suivi, recette, mise en production | juin – août 2027 | Tableau de bord, notifications, RGPD, déploiement Lyon 1 |
| J6 Après le pilote | sept. – déc. 2027 | Questionnaires, vue animateur, frise, carte mentale, matrice, GEASE et CODEV, présentation, LTI |

### Tranche MVP de démonstration (décidée le 2026-12-10)

Avant de dérouler les jalons, une **tranche verticale** rend le parcours
complet démontrable à l'équipe dès **janvier 2027**, pour recueillir ses
retours tôt. Chaque story ne livre que le strict nécessaire ; le reste du
jalon d'origine vient ensuite.

| # | Story MVP | Reprend | Contenu minimal |
|---|---|---|---|
| M1 | Permissions par périmètre | J0-05 | Rôles, `ScopedViewSet`, refus hors périmètre |
| M2 | Stockage des fichiers | J0-06 | Dépôt de fichier par empreinte, images nettoyées |
| M3 | Référentiel GEII | 7 et 8 | PN 2027 GEII chargé depuis un fichier du dépôt (en attendant un export Orébut), page de consultation |
| M4 | Comptes et rôles | 10 et 12 | Import CSV des étudiants et groupes ; rôles attribués par l'admin Django |
| M5 | Situations | 13 | SAÉ (créée par l'équipe) et situation personnelle |
| M6 | Traces | 14 | Dépôt (texte, fichier, photo), contextualisation, bibliothèque simple |
| M7 | PAÉ et preuves | 21 | Un PAÉ par compétence, preuve = trace + analyse « prouver » (champs simples, sans moteur de guides) |
| M8 | Évaluation des AC | 23 | Échelle NACQ → dépassé, axes obligatoires selon le niveau, retour visible par l'étudiant |
| M9 | Démonstration | — | Commande de données de démo (étudiants, SAÉ, traces factices), parcours de bout en bout testé, guide de démo |

Ensuite reprennent, dans l'ordre : ScoDoc et CAS réel (J1), capture mobile
et sessions (J2), moteur de guides et méthodes (J3), PAÉ final, jury et PDF
(J4). La date du pilote (rentrée 2027) ne change pas.

**J0 : socle**
1. **[S]** Initialiser le dépôt : Django 6, `uv`, réglages par environnement,
   PostgreSQL, ruff, mypy, bandit, pre-commit, `LICENSE` MIT, README.
2. **[S]** Initialiser le front : Vite, React 19, TypeScript strict,
   Tailwind 4, React Aria, React Router, TanStack Query, orval branché sur
   drf-spectacular.
3. **[S]** CI complète (back, front, licences, OpenAPI à jour).
4. **[M]** Modèle `User` personnalisé, `Department`, connexion CAS (backend
   repris de Pilotage IUT), session et CSRF, `GET /me`.
5. **[M]** `authz` : `RoleAssignment`, prédicats django-rules,
   `ScopedViewSet`, test « toutes les vues sont filtrées », première matrice
   de permissions.
6. **[M]** Stockage par empreinte : `StoredFile`, normalisation des images
   (HEIC, EXIF), `/files/{sha}` avec X-Accel-Redirect, django-tasks et worker.

**J1 : référentiel et organisation**
7. **[M]** Import Orébut XML et versions de PN, avec emprunts.
8. **[S]** Consultation du référentiel (API et page).
8b. **[M]** Référentiel saisi dans le site par l'administrateur : ajouts locaux
    (parcours, compétences, niveaux, AC, CE, situations professionnelles),
    corrections, suppression d'un ajout non relié ; l'import national ne touche
    jamais un ajout local.
9. **[M]** Client ScoDoc 9 en lecture seule et synchronisation idempotente
   avec rapport.
10. **[S]** Import CSV des étudiants et des groupes.
11. **[S]** Rattachement CAS ↔ étudiant, avec vérification sur des comptes
    réels de Lyon 1.
12. **[S]** Rôles et affectations (directeur des études).

**J2 : situations et traces**
13. **[M]** Situations institutionnelles et personnelles, stage et
    alternance (`WorkPlacement`).
14. **[M]** Traces : dépôt, édition, contextualisation, bibliothèque avec
    filtres et recherche plein texte.
15. **[L → découpée]** Capture mobile en PWA : 15a écran `/capture` ;
    15b file d'envoi hors ligne ; 15c endpoint idempotent.
16. **[M]** Sessions, stations, équipes (génération automatique), traces
    d'équipe partagées.
17. **[S]** Livrables et rendus (marqués « en retard » après l'échéance).

**J3 : réflexivité et PAÉ**
18. **[M]** Moteur de guides : schéma, versions, `GuideResponse`, types
    texte, choix et lien vers une trace ; `GuideForm` côté front.
19. **[M]** Type « chaîne répétable » et méthode 5 Pourquoi ; méthode Gibbs ;
    guides par défaut des 6 moments.
20. **[S]** Étayage dégressif (questions obligatoires selon le semestre).
21. **[M]** PAÉ par compétence, preuves par référence, réutilisation d'une
    trace, statut de complétude.
22. **[S]** Positionnements en ajout seul et affichage des écarts.
23. **[M]** Évaluation d'AC avec axes (règle par département), publication,
    notification.
24. **[M]** Grille d'évaluation étudiants × AC, avec réutilisation des axes.
25. **[S]** Commentaires (y compris sur une question précise) et demandes de
    reprise.
26. **[M]** Vue de progression sur 3 ans et liste des axes ouverts.

**J4 : PAÉ final et jury**
27. **[M]** Échéances et création des PAÉ finaux ; modèles de sortie
    autorisés ou imposés.
28. **[M]** `build_portfolio_document`, soumission, instantané immuable, gel
    à l'échéance.
29. **[M]** Moteurs de rendu « document guidé » et « document libre »
    (blocs, preuves insérées) ; vue normalisée pour le jury.
30. **[M]** Jurys, file d'évaluation, 5 critères avec axes, décision A / NA,
    note configurable, texte, publication ; évaluation de la démarche en S1.
31. **[M]** PDF par Gotenberg (routes `/print`, jeton signé, vue normalisée
    en annexe).

**J5 : suivi, recette, mise en production**
32. **[M]** Tableau de bord du référent (régularité, traces à relire) et
    tableau de bord du département.
33. **[S]** Notifications dans l'application et par courriel.
34. **[S]** Export de l'archive RGPD (JSON et fichiers).
35. **[S]** Plan d'action à partir des axes.
36. **[M]** `deploy.sh`, Docker Compose de référence, `docs/installation.md`,
    sauvegardes, fiche RGPD avec le DPO.
37. **[M]** Recette avec des collègues, test de charge du scénario de jeu,
    audit d'accessibilité.

**J6 : après le pilote (SHOULD)**
38. **[M]** Questionnaires et import GIFT (quiz avant, après, J+30).
39. **[S]** Vue animateur du jeu (état des dépôts par station).
40. **[M]** Séances collectives GEASE et CODEV (mode animateur, traces
    privées).
41. **[M]** Moteurs de rendu frise, carte mentale et matrice.
42. **[M]** Portfolio de présentation et liens de partage.
43. **[M]** Moodle LTI 1.3.
44. **[S]** Méthodes Ishikawa, QQOQCCP et RETEX (types choix et tableau).

## 16. Points tranchés le 2026-12-10

| Point | Décision |
|---|---|
| Rendu PDF | Gotenberg (Chromium) à la place de WeasyPrint |
| Forge | GitHub public dès maintenant, CI GitHub Actions |
| Hébergement | Docker sur le poste de développement pour les tests, puis la VM de Lyon 1 qui héberge Elexia, Pilotage et MonStage |
| Calendrier | Pilote GEII à la rentrée 2027 maintenu |
| ScoDoc | Client et règle de rattachement CAS repris de MonStage ; demander un compte d'API en lecture seule propre à Jalonia |

Reste à obtenir : **un export Orébut réel** (GEII PN 2022, puis PN 2027).
