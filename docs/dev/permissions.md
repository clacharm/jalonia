# Permissions par périmètre

Règle de base de Jalonia : **aucune donnée n'est lue sans filtre de
périmètre.** Une vue de l'API qui sert un modèle hérite de `ScopedViewSet` ;
un test de garde (`tests/authz/test_all_views_scoped.py`) échoue sinon.

## Les rôles

Un enseignant reçoit des **affectations de rôle** (`RoleAssignment`) dans un
département, éventuellement limitées à un périmètre plus étroit et à une
période de validité. Les étudiants n'ont pas de rôle : ils sont
**propriétaires** de leurs objets (traces, PAÉ…).

| Rôle | Périmètres permis |
|---|---|
| `admin`, `director` | tout le département |
| `pae_referent`, `ppp_teacher` | département, semestre ou groupe |
| `situation_lead`, `academic_tutor`, `animator` | une situation |
| `competence_lead` | une compétence |
| `jury_member` | un jury |

La liste fait foi dans `apps/authz/roles.py` (`ROLE_SCOPES`). Une affectation
expirée, pas encore commencée, ou portée par un compte désactivé ne donne
aucun droit (`RoleAssignment.objects.active()`).

L'administrateur technique n'a pas accès au contenu pédagogique sans rôle
pédagogique.

## Brancher un nouveau modèle

1. **Fonction de périmètre** : ce que l'utilisateur peut *voir*. Sans elle,
   le modèle ne peut pas être servi (`ScopeNotRegistered`).

   ```python
   # apps/traces/apps.py, dans ready()
   from apps.authz.scoping import register_scope


   def scope_traces(user, qs):
       departments = RoleAssignment.objects.active().filter(user=user).values("department")
       return qs.filter(Q(owner=user) | Q(situation__department__in=departments))


   register_scope(Trace, scope_traces)
   ```

2. **Règles d'écriture** avec django-rules, dans `apps/<app>/rules.py`
   (chargé automatiquement). Noms : `<app>.add_<modèle>`,
   `<app>.change_<modèle>`, `<app>.delete_<modèle>`.

   ```python
   import rules
   from apps.authz.rules import is_director_of, is_owner

   rules.add_perm("traces.change_trace", is_owner)
   rules.add_perm("traces.delete_trace", is_owner | is_director_of)
   ```

   Prédicats communs (`apps/authz/rules.py`) : `is_director_of`,
   `has_role_in_department`, `is_owner`. Ils lisent l'attribut
   `department` (ou `owner`) de l'objet.

3. **Vue** : hériter de `ScopedModelViewSet` (ou de `ScopedViewSet` et des
   mixins voulus, **`ScopedViewSet` en premier**) et définir
   `base_queryset()`. Ne jamais redéfinir `get_queryset()` : la classe le
   refuse.

   ```python
   class TraceViewSet(ScopedModelViewSet):
       serializer_class = TraceSerializer

       def base_queryset(self):
           return Trace.objects.select_related("situation").order_by("-created_at")
   ```

4. **Tests** : reprendre la matrice de `tests/authz/test_scoping.py` (rôle ×
   liste, lecture, création, modification, suppression) avec les rôles qui
   comptent pour le modèle, et toujours un utilisateur d'un autre
   département et un inconnu.

## Comportements garantis

- Un objet **hors périmètre** renvoie **404**, exactement comme un objet
  inexistant : on ne révèle pas son existence.
- Une **création refusée** renvoie 403 et n'enregistre rien (la règle est
  vérifiée sur l'objet réel, dans une transaction annulée en cas de refus).
- Un utilisateur **anonyme** reçoit 401 ; un utilisateur connecté sans droit
  d'écriture reçoit 403.

## Étudiants, semestres et groupes (`apps/organization`)

| Objet | Qui le voit |
|---|---|
| `Semester`, `Group` | tout rôle en vigueur dans le département ; l'étudiant, ses semestres et ses groupes |
| `Enrollment` | directeur ; `pae_referent` et `ppp_teacher` selon leur périmètre (département, semestre, groupe) ; l'étudiant, ses inscriptions |

Un périmètre semestre ou groupe ne compte que s'il appartient au département
de l'affectation. Dans l'admin Django, le formulaire d'affectation propose le
semestre ou le groupe dans une liste et refuse celui d'un autre département.
Le NIP n'est jamais servi par l'API.

## Situations (`apps/situations`)

| Situation | Qui la voit | Qui la modifie |
|---|---|---|
| Institutionnelle (SAÉ, projet, jeu) | tout rôle du département ; les étudiants inscrits (actifs) au semestre et, si un public est choisi, membres d'un de ses groupes ou cités dans sa liste (`reaching`) ; seuls ceux-là y déposent des traces | le directeur (création, suppression) ; le `situation_lead` de **cette** situation (modification) |
| Personnelle | l'étudiant ; le directeur du département ; le `pae_referent` qui suit l'étudiant | l'étudiant seul |

Le public choisi (`audience`) n'est jamais servi à un étudiant.

`ScopedViewSet` revérifie la règle `change_…` **après** une modification :
déplacer une SAÉ vers le semestre d'un département que l'on ne dirige pas
est refusé (403) et annulé.

## Traces (`apps/traces`)

| Qui | Voit | Modifie |
|---|---|---|
| Étudiant | ses traces | ses traces (dépôt, modification, suppression douce) |
| Directeur | les traces des situations de son département | — |
| `situation_lead` | les traces de **sa** situation | — |
| `pae_referent` | les traces des étudiants qu'il suit | — |

Un étudiant ne dépose que dans ses situations personnelles ou dans une
situation institutionnelle d'un semestre où son inscription est active
(`can_deposit`). Une trace supprimée (suppression douce) n'est plus vue de
personne. Les fichiers d'une trace sont lisibles par qui voit la trace
(`trace_file_referent`, enregistré avec `register_file_referent`).

## PAÉ et preuves (`apps/pae`)

| Qui | Voit | Modifie |
|---|---|---|
| Étudiant | ses PAÉ et ses preuves | ses preuves (avec ses traces, dans ses PAÉ) |
| Directeur | les PAÉ des étudiants inscrits dans son département | — |
| `pae_referent` | les PAÉ des étudiants qu'il suit | — |
| `competence_lead` | les PAÉ de **sa** compétence, pour les étudiants de son département | — |
| `situation_lead` | les preuves dont la trace vient de **sa** situation (pas le PAÉ) | — |

Une preuve dont la trace est supprimée n'est vue de personne. Une trace qui sert
de preuve ne peut pas être supprimée. Les fichiers d'une trace sont lisibles par
qui voit une preuve qui l'utilise (`proof_file_referent`).

## Évaluations et positionnements (`apps/pae`)

| Qui | Évalue (brouillon, publication) | Lit |
|---|---|---|
| `situation_lead` | les AC visés par **sa** situation | les évaluations publiées de sa situation |
| `competence_lead` | les AC de **sa** compétence, pour les étudiants de son département | les évaluations publiées des étudiants de son département |
| Co-évaluateur (tout rôle dans le département) | modifie le brouillon, ne publie pas | ses brouillons |
| Directeur, `pae_referent` | — | les évaluations publiées des étudiants qu'ils suivent |
| Étudiant | se positionne (ajout seul) sur ses AC ouverts | ses évaluations publiées |

Une évaluation publiée est définitive : ni modification ni suppression (403).
Celui qui publie doit pouvoir évaluer **chaque** AC de l'évaluation.
Les co-évaluateurs possibles (`GET /assessments/assessors/?student=`) sont les personnels
ayant un rôle actif dans un département de l'étudiant ; la liste est réservée à ces mêmes personnels.

**Régressions** (`/api/v1/regressions/`) : une régression publiée est vue par le
`competence_lead` de la compétence de l'AC (dans un département de l'étudiant) et par le
directeur. Seul le premier la tranche, une fois (maintenue, ou annulée avec un motif) ;
les autres reçoivent 403, et 404 hors périmètre.

## Référentiel (`apps/referentials`)

| Qui | Voit | Peut |
|---|---|---|
| Tout utilisateur connecté | tout le référentiel | rien de plus |
| Administrateur du référentiel (super-utilisateur, ou rôle `admin` en vigueur dans le département dont le code est celui du référentiel) | tout le référentiel | ajouter un parcours, une compétence, un niveau, un AC, une CE, une situation professionnelle (provenance « ajout local ») ; corriger un texte ; supprimer un ajout local qui n'est relié à rien |

- Règles `referentials.{add,change,delete}_<modèle>` = `administers_referential` (`apps/referentials/editing.py`).
- Un élément national garde ses repères (code, numéro, parcours) : 400 si on tente de les changer. Il ne se supprime pas (400).
- Un ajout local relié à une SAÉ, une preuve, une évaluation ou un PAÉ ne se supprime pas (409, avec la liste des liens).
- Le directeur des études ne modifie pas le référentiel (403).

## Connecteurs ScoDoc (`apps/integrations`)

| Qui | Voit | Lance une synchronisation |
|---|---|---|
| Directeur des études | les connecteurs et l'historique des synchronisations de son département | oui (`POST /connectors/<uuid>/sync/`) |
| Autres rôles, étudiants | rien (liste vide, 404 sur un connecteur) | non |

Les identifiants ScoDoc ne sont jamais servis ni stockés en base : l'API dit seulement s'ils
sont présents dans l'environnement (`credentials_present`). Les rapports ne contiennent aucun NIP.

## Vues dispensées

Seules quelques vues de `/api/v1/` ne servent aucun modèle filtrable. Elles
sont listées avec leur justification dans `UNSCOPED_VIEWS_ALLOWED`
(`apps/authz/api.py`) : la santé de l'API, `/me`, les fichiers (contrôle
fichier par fichier) et l'import CSV des étudiants (directeur du
département : 404 sans rôle dans le département, 403 avec un autre rôle).
