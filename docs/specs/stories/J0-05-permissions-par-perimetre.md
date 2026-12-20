# Story J0-05 : Rôles et permissions par périmètre

**Estimation** : M
**Dépendances** : J0-04

## Contexte architectural

Dans Jalonia, la sécurité repose sur une règle : **aucune donnée n'est lue
sans filtre de périmètre**. Les enseignants ont des rôles limités à un
périmètre : département, semestre, groupe, situation, compétence ou jury.
Les étudiants n'ont pas de rôle : ils sont propriétaires de leurs objets.
Cette story pose le cadre : modèle de rôles, prédicats django-rules, vue de
base `ScopedViewSet`, test qui garantit qu'aucune vue ne contourne le
filtre, et matrice de tests. Les objets métier (traces, PAÉ…) arrivent plus
tard ; ils ne feront que brancher leurs fonctions de périmètre.

- **Module concerné** : `apps/authz`
- **Patterns à suivre** : `apps/authz/` de Pilotage IUT (accès par
  formation et par département, tests `test_department_scoping.py` et
  `test_no_leak.py`)
- **Points d'intégration** : toutes les vues API à venir

## Fichiers concernés

| Fichier | Action | Description |
|---|---|---|
| `apps/authz/models.py` | CRÉER | `RoleAssignment` |
| `apps/authz/roles.py` | CRÉER | Énumération `Role` et périmètres autorisés par rôle |
| `apps/authz/rules.py` | CRÉER | Prédicats django-rules (`is_director_of`, `has_role_in_department`…) |
| `apps/authz/scoping.py` | CRÉER | Registre des fonctions de périmètre : `register_scope(model, fn)`, `scope_queryset(user, qs)` |
| `apps/authz/api.py` | CRÉER | `ScopedViewSet`, `ScopedPermission` |
| `apps/authz/admin.py` | CRÉER | Gestion des affectations |
| `apps/core/api.py` | MODIFIER | `/me` renvoie les rôles et les départements |
| `config/settings/base.py` | MODIFIER | `rules` dans `INSTALLED_APPS` et `AUTHENTICATION_BACKENDS` |
| `tests/authz/test_roles.py`, `test_scoping.py`, `test_all_views_scoped.py` | CRÉER | |

## Implémentation

### Étape 1 : `RoleAssignment`

```python
class RoleAssignment(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="roles")
    role = models.CharField(max_length=32, choices=Role.choices)
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    # Champs de périmètre facultatifs : les clés étrangères arrivent avec leurs applications (J1+).
    scope_type = models.CharField(max_length=32, blank=True)  # semester, group, situation, competence, jury
    scope_id = models.UUIDField(null=True, blank=True)
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)
```

- `Role` : `admin`, `director`, `situation_lead`, `competence_lead`,
  `pae_referent`, `ppp_teacher`, `academic_tutor`, `animator`,
  `jury_member`.
- `ROLE_SCOPES` dans `roles.py` liste les types de périmètre permis par
  rôle (ex. `situation_lead` → `{"situation"}`, `director` → `{""}`). La
  validation `clean()` et une contrainte CHECK (sur la nullité de
  `scope_type` et `scope_id`) s'en assurent.
- Une affectation hors de sa période de validité est ignorée.
- Dès qu'une application cible existe, on remplace `scope_type` et
  `scope_id` par de vraies clés étrangères (story J1).

### Étape 2 : registre de périmètres

```python
ScopeFn = Callable[[User, QuerySet[M]], QuerySet[M]]


def register_scope(model: type[M], fn: ScopeFn[M]) -> None: ...
def scope_queryset(user: User, qs: QuerySet[M]) -> QuerySet[M]:
    """Applique la fonction de périmètre du modèle. Lève ScopeNotRegistered si le modèle n'en a pas."""
```

Un modèle sans fonction de périmètre enregistrée **ne peut pas** être servi
par l'API : refuser par défaut.

### Étape 3 : `ScopedViewSet`

- `get_queryset()` est `final` : il appelle `scope_queryset(request.user,
  self.base_queryset())`. Les sous-classes définissent `base_queryset()`.
- `ScopedPermission` vérifie les actions d'écriture avec des prédicats
  django-rules (`has_object_permission`).
- Un objet hors périmètre renvoie **404**, pas 403, pour ne pas révéler son
  existence.

### Étape 4 : test de garde global

`test_all_views_scoped.py` parcourt toutes les routes de `/api/v1/`. Toute
vue qui sert un modèle doit hériter de `ScopedViewSet`, ou figurer dans une
liste blanche justifiée : `health`, `me`, schéma. Sinon, le test échoue.

### Étape 5 : `/me`

`/me` ajoute `roles: [{role, department, scope_type, scope_id}]` et
`departments` (déduits des rôles et des inscriptions).

## Tests requis

### Tests unitaires

| Test | Description |
|---|---|
| `test_role_perimetre_valide` | `situation_lead` sans périmètre de type situation est refusé (`clean`) |
| `test_role_hors_periode_ignore` | Une affectation expirée ne donne aucun droit |
| `test_scope_non_enregistre_refuse` | `scope_queryset` sur un modèle sans fonction de périmètre lève une erreur |
| `test_directeur_voit_son_departement_seulement` | Prédicat `is_director_of` sur deux départements |

### Tests d'intégration et de sécurité (`security`)

| Test | Description |
|---|---|
| `test_toutes_les_vues_sont_filtrees` | Le test de garde global (étape 4) |
| `test_objet_hors_perimetre_renvoie_404` | Avec un modèle factice de test, l'objet d'un autre département renvoie 404 |
| `test_matrice_roles_modele_factice` | Matrice paramétrée rôle × action (liste, lecture, création, modification, suppression) sur le modèle factice, avec les résultats attendus |
| `test_me_liste_les_roles` | `/me` renvoie les rôles actifs uniquement |

## Critères Done

- [ ] Couverture de **100 %** sur `apps/authz` (lignes et branches)
- [ ] Le test de garde global échoue bien si l'on ajoute une vue non
      filtrée (vérifié une fois, puis retiré)
- [ ] La documentation `docs/dev/permissions.md` explique comment brancher
      un nouveau modèle (fonction de périmètre, prédicats, tests)

## Notes

- Le modèle factice de test vit dans `tests/authz/testapp/`, sans
  migration en production.
- L'administrateur technique n'a **pas** accès au contenu pédagogique sans
  rôle pédagogique. C'est une règle à tester dès qu'il existera du contenu
  (J2).
