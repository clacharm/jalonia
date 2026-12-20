# Contribuer à Jalonia

## Branches et pull requests

- `main` est protégée : toute modification passe par une pull request dont la
  CI est verte (jobs `secrets`, `backend`, `frontend`, `openapi`, `licences`).
- Une branche et une pull request par story (`docs/specs/stories/`).
- Fusion en *squash* ; le titre de la PR devient le message du commit.

## Messages de commit

[Conventional Commits](https://www.conventionalcommits.org/fr/), en anglais :
`feat(core): …`, `fix(front): …`, `docs: …`, `ci: …`, `test: …`. Le hook
`gitlint` vérifie le format.

## Contrôles avant commit (obligatoires)

```bash
uv tool install pre-commit
pre-commit install          # installe aussi le hook commit-msg
```

Les hooks recherchent les secrets (gitleaks), les failles courantes (bandit)
et vérifient le lint (ruff, ESLint). Ne les contournez jamais
(`--no-verify`) : la CI applique les mêmes contrôles.

## Secrets et données personnelles

- Aucun mot de passe, jeton ou clé dans le dépôt : variables d'environnement
  uniquement (`.env`, ignoré par git ; modèle dans `.env.example`).
- Les fixtures et réponses enregistrées (ScoDoc, CAS) sont **anonymisées**.

## Tests

- Backend : `uv run pytest -n 4` (pytest, pytest-django, factory-boy) ;
  couverture minimale 80 %.
- Front : `npm test` (Vitest, Testing Library).
- Écrire le test avant le code quand c'est possible.

## Licences

Le projet est sous licence MIT. Une nouvelle dépendance doit avoir une licence
compatible : voir [docs/licences.md](docs/licences.md).
