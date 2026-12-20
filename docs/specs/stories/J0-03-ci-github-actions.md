# Story J0-03 : Intégration continue (GitHub Actions)

**Estimation** : S
**Dépendances** : J0-01, J0-02

## Contexte architectural

Le dépôt est public sur GitHub (`clacharm/jalonia`). Le secret scanning et le
blocage des secrets à l'envoi sont déjà activés, et un pre-commit lance
gitleaks et bandit. La CI doit vérifier à chaque pull request :
- la qualité du code ;
- les tests sur PostgreSQL ;
- la cohérence entre l'API et le front (schéma OpenAPI à jour) ;
- les licences des dépendances (projet MIT) ;
- **l'absence de secret** dans tout l'historique.

- **Module concerné** : `.github/`
- **Patterns à suivre** : étapes de `.gitlab-ci.yml` de Pilotage IUT
- **Points d'intégration** : toutes les stories suivantes

## Fichiers concernés

| Fichier | Action | Description |
|---|---|---|
| `.github/workflows/ci.yml` | CRÉER | Jobs `secrets`, `backend`, `frontend`, `openapi`, `licences` |
| `.github/dependabot.yml` | CRÉER | Hebdomadaire : uv, npm, github-actions |
| `.github/pull_request_template.md` | CRÉER | Story liée, tests, captures si interface, case « aucun secret » |
| `scripts/check-licenses.sh` | CRÉER | Licences autorisées pour Python et npm |
| `docs/licences.md` | CRÉER | Politique et exceptions (ex. LGPL de libheif) |
| `CONTRIBUTING.md` | CRÉER | Branches, Conventional Commits, pre-commit obligatoire, tests |
| `SECURITY.md` | CRÉER | Comment signaler une vulnérabilité (signalement privé GitHub) |

## Implémentation

### Étape 1 : job `secrets` (le premier, et bloquant)

- `actions/checkout` avec `fetch-depth: 0`, puis la version épinglée du
  binaire gitleaks (téléchargement vérifié par sa somme de contrôle) :
  `gitleaks git . --redact --config .gitleaks.toml`.
- Les autres jobs dépendent de celui-ci (`needs: secrets`).

### Étape 2 : job `backend`

- Service `postgres:17`. Le mot de passe est une valeur **propre à la CI,
  écrite dans le workflow** : elle ne protège qu'un conteneur jetable et
  n'est pas un secret. Elle est autorisée dans `.gitleaks.toml` par un
  commentaire `gitleaks:allow` sur la ligne.
- `astral-sh/setup-uv` avec cache, puis `uv sync --frozen`.
- `ruff check`, `ruff format --check`, `mypy`, `bandit -c pyproject.toml -r
  apps config`.
- `makemigrations --check --dry-run`.
- `pytest -n 4 --cov --cov-branch --cov-report=term-missing
  --cov-fail-under=80`.

### Étape 3 : job `frontend`

`actions/setup-node` (LTS), `npm ci`, `lint`, `typecheck`, `test`, `build`.

### Étape 4 : job `openapi`

Régénère `openapi.yaml` et le client orval, puis `git diff --exit-code`.

### Étape 5 : job `licences`

- Python : `pip-licenses` sans les dépendances de développement. npm :
  `license-checker-rseidelsohn --production --onlyAllow`.
- Licences autorisées : MIT, BSD-2/3, Apache-2.0, ISC, PSF, MPL-2.0. La LGPL
  est tolérée en liaison dynamique, si elle est documentée.

### Étape 6 : sécurité du workflow

- `permissions: contents: read` au niveau du workflow.
- Actions **épinglées par SHA**, mises à jour par Dependabot.
- Aucun `secrets.*` n'est nécessaire en J0. Si un secret devient
  nécessaire plus tard, il passe par les *Environments* GitHub, et **jamais
  sur `pull_request_target`**.
- `concurrency` : annuler les exécutions précédentes sur la même branche.

## Tests requis

| Test | Description |
|---|---|
| Faux secret | Une PR jetable avec un faux jeton : le job `secrets` échoue |
| Lint cassé | Une PR jetable qui casse le lint : échec, puis succès une fois corrigée |
| Schéma non régénéré | Modifier une vue sans régénérer `openapi.yaml` : le job `openapi` échoue |

## Critères Done

- [ ] La CI passe sur `main`, badge dans le README
- [ ] Protection de `main` : PR obligatoire et jobs `secrets`, `backend`,
      `frontend`, `openapi` et `licences` obligatoires
- [ ] CI en moins de 10 min
- [ ] `SECURITY.md` en place, signalement privé de vulnérabilité activé sur
      GitHub

## Notes

- `pytest -n 4` au plus, conformément à la règle de charge machine.
- Les tests d'intégration ScoDoc utilisent des réponses enregistrées et
  **anonymisées** (respx), jamais une vraie instance.
