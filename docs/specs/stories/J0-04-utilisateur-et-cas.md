# Story J0-04 : Utilisateur, département et connexion CAS

**Estimation** : M
**Dépendances** : J0-01

## Contexte architectural

La seule voie de connexion est le CAS de l'université (django-cas-ng). La
session Django (cookie HttpOnly) sert ensuite à l'API, avec le CSRF. Un
utilisateur **inconnu de l'instance n'obtient aucun accès** : les comptes
viennent de ScoDoc, du CSV ou d'un administrateur, et ne sont jamais créés à
la connexion. Le modèle `User` personnalisé doit être **la première
migration** du projet.

- **Module concerné** : `apps/core` (User, Department), `apps/authz/backends`
- **Patterns à suivre** :
  - backend CAS de Pilotage IUT (`apps/authz/backends/cas.py` : liste
    blanche, attributs, le CAS de Lyon 1 transmet `name`) ;
  - backend de MonStage GEII (`apps/core/backends/cas.py` : identifiant
    étudiant `^p\d+$` = `p` + NIP, nettoyage de l'URL de service) ;
  - **ne pas activer** `django_cas_ng.middleware.CASMiddleware`.
- **Points d'intégration** : front (`/auth/login?next=`, `GET /api/v1/me`),
  `authz` (J0-05), synchronisation ScoDoc (J1)

## Fichiers concernés

| Fichier | Action | Description |
|---|---|---|
| `apps/core/models.py` | CRÉER | `User` (AbstractUser + uuid, student_number), `Department` |
| `apps/core/migrations/0001_initial.py` | CRÉER | Première migration du projet |
| `apps/core/admin.py` | CRÉER | Administration Django (réservée aux super-utilisateurs) |
| `apps/authz/__init__.py`, `apps.py` | CRÉER | |
| `apps/authz/backends/cas.py` | CRÉER | `JaloniaCASBackend` |
| `apps/authz/identity.py` | CRÉER | `resolve_cas_identity(username, attributes) -> User \| None` |
| `apps/authz/views.py`, `urls.py` | CRÉER | `/auth/login`, `/auth/logout`, `/auth/callback` (vues django-cas-ng), contrôle de `next` |
| `apps/core/api.py` | CRÉER | `GET /api/v1/me` |
| `config/settings/base.py` | MODIFIER | `AUTH_USER_MODEL`, `CAS_*`, `AUTHENTICATION_BACKENDS` |
| `.env.example` | MODIFIER | `CAS_SERVER_URL`, `CAS_STUDENT_USERNAME_PATTERN` (valeurs factices) |
| `tests/factories.py` | CRÉER | `UserFactory`, `StudentFactory`, `DepartmentFactory` |
| `tests/authz/test_cas_backend.py`, `tests/core/test_me.py` | CRÉER | |

## Implémentation

### Étape 1 : modèles (première migration)

```python
class User(AbstractUser):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    student_number = models.CharField(max_length=20, null=True, blank=True, unique=True)  # code NIP
    # username = identifiant CAS ; email peut être vide


class Department(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=20, unique=True)  # GEII
    name = models.CharField(max_length=200)
    settings = models.JSONField(default=dict)  # validé par un schéma (stories J3+)
```

`AUTH_USER_MODEL = "core.User"`, puis `makemigrations core` en premier.

### Étape 2 : résolution d'identité

`resolve_cas_identity` :
1. Si l'identifiant correspond à `CAS_STUDENT_USERNAME_PATTERN` (par défaut
   `^p(\d+)$`), on extrait le NIP et on cherche `User.student_number`.
2. Sinon, on cherche par `username` (insensible à la casse), puis par
   `email` si le CAS en transmet un, comme dans Pilotage et MonStage.
3. Si le compte est trouvé et que son `username` diffère, on enregistre
   l'identifiant CAS pour les connexions suivantes.
4. Sinon, on renvoie `None` : **aucune création**, et l'événement est
   journalisé sans donnée personnelle (identifiant haché).
5. Un compte `is_active=False` est refusé.

### Étape 3 : backend et vues

- `JaloniaCASBackend(CASBackend)` surcharge `authenticate` pour appeler
  `resolve_cas_identity`. `CAS_CREATE_USER = False`,
  `CAS_APPLY_ATTRIBUTES_TO_USER = False`.
- `/auth/login?next=/chemin` : `next` n'est accepté que s'il s'agit d'un
  chemin relatif du même site (`url_has_allowed_host_and_scheme`). Sinon on
  utilise `/`.
- Refus : page HTML simple en français (« Votre compte n'est pas encore
  ouvert dans Jalonia. Contactez le responsable de votre département. »).
- `/auth/logout` : fin de la session Django, puis déconnexion CAS.

### Étape 4 : `GET /api/v1/me`

Renvoie `{uuid, username, first_name, last_name, email, is_student,
departments: []}`. Les rôles arrivent en J0-05. Il ne renvoie **jamais** le
NIP.

## Tests requis

### Tests unitaires

| Test | Description | Fixture |
|---|---|---|
| `test_identite_etudiant_par_nip` | `p12345678` trouve l'étudiant de NIP 12345678 | `StudentFactory` |
| `test_identite_personnel_par_username` | Un identifiant non étudiant trouve le compte par username | `UserFactory` |
| `test_identite_personnel_par_email` | À défaut, le compte est trouvé par l'e-mail transmis par le CAS | `UserFactory` |
| `test_identite_inconnue_refusee_sans_creation` | Identifiant inconnu : `None`, et le nombre d'utilisateurs ne change pas | — |
| `test_identite_compte_inactif_refuse` | `is_active=False` : refus | `UserFactory` |
| `test_motif_etudiant_configurable` | Un autre motif (autre université) est pris en compte | `settings` |

### Tests d'intégration

| Test | Description | Setup |
|---|---|---|
| `test_connexion_cas_ouvre_session` | Callback avec un ticket valide (client CAS simulé) : session ouverte, redirection vers `next` | Mock de `verify_ticket` |
| `test_next_externe_ignore` | `next=https://exemple.org` redirige vers `/` | idem |
| `test_me_anonyme_401` | `GET /api/v1/me` sans session renvoie 401 (décision du 2026-12-10 : 401 = non connecté, 403 = interdit) | `client` |
| `test_me_ne_renvoie_pas_le_nip` | La réponse ne contient pas `student_number` | `StudentFactory` |
| `test_api_exige_csrf` | Un POST de l'API sans jeton CSRF est refusé | `client` avec `enforce_csrf_checks=True` |

## Critères Done

- [ ] `0001_initial` de `core` est la première migration du projet
- [ ] Aucun compte n'est créé par la connexion CAS (test dédié)
- [ ] Redirection ouverte impossible (test dédié)
- [ ] Aucun identifiant CAS réel ni NIP réel dans les tests : uniquement des
      valeurs factices
- [ ] Couverture de 100 % sur `apps/authz/identity.py`

## Notes

- Le CAS de Lyon 1 transmet `name` (ni `sn` ni `givenName`) : reprendre la
  fonction `_identity` de Pilotage IUT.
- Le motif étudiant est un réglage, pour que d'autres universités puissent
  l'adapter.
