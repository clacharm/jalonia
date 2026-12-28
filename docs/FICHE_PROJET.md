---
nom: Jalonia
resume: Plateforme libre pour le portfolio d'apprentissage et d'évaluation (PAÉ) et l'approche par compétences dans les IUT.
categorie: service en ligne
etat: en développement
niveau: 3
version: 0.1.0
prochaine_etape: Recueillir les avis sur les écrans et préparer la démonstration de janvier 2027.
verifie_le: 2026-12-28
---

# Jalonia : fiche d'état

## À quoi il sert

Jalonia suit la démarche PAÉ du BUT, d'après le programme national 2027. L'étudiant dépose des traces, en fait des
preuves et compose son PAÉ. Les enseignants valident et évaluent, puis un jury évalue le PAÉ final. L'étudiant peut
aussi en tirer un portfolio pour les entreprises.

Il est prévu une installation par IUT, reliée au CAS et à ScoDoc 9 en lecture seule. Pilote visé : le département GEII
de l'IUT Lyon 1, à la rentrée 2027. Le projet s'appelait **Praxeo** jusqu'au 20 décembre 2026.

## Où il en est

**Fait** (d'après le journal Git, 10 au 20 décembre 2026) :

- comptes, rôles limités à un périmètre, référentiel GEII, import des étudiants, client ScoDoc ;
- situations, traces, preuves à plusieurs traces, circuit de validation ;
- grilles d'évaluation versionnées, évaluation des apprentissages critiques, film de la progression ;
- carnet de suivi en Kanban et Gantt, équipes de projet ;
- PAÉ final : demande, composition, jurys, note, exports ;
- portfolio entreprise avec lien de partage ;
- base de démonstration avec données fictives.

**En cours** : préparation de la démonstration de janvier 2027 ; proposition de [calendrier PAÉ / SAÉ](guide/synchronisation-pae-sae.md) à valider.

**Reste à faire** : retours sur les écrans, essais avec les vrais ScoDoc et CAS, installation en production. Le
référentiel GEII chargé est une version provisoire du programme 2027.

## Technique

- Python 3.12 ou plus, Django 6, Django REST Framework, PostgreSQL.
- React 19, TypeScript, Vite ; Gotenberg pour les PDF.
- Dossiers : `apps/`, `frontend/`, `docker/`, `docs/specs/`, `docs/guide/`.
- Références : [spécification](specs/01-specification.md) et [plan technique](specs/02-plan-technique.md).

## Lancer et tester

```bash
cp .env.example .env          # puis choisir un mot de passe PostgreSQL local
docker compose --env-file .env -f docker/compose.dev.yml up -d
uv sync
uv run python manage.py migrate
uv run python manage.py runserver 8030
cd frontend && npm ci && npm run dev      # port 5175, dans un autre terminal
uv run pytest -n 4
```

Démonstration : [guide/demo.md](guide/demo.md).

## Dépôts et mise en service

- `origin` : GitHub, [clacharm/jalonia](https://github.com/clacharm/jalonia). Dépôt principal, **public**.
- `main` est protégée : une branche et une pull request par sujet, fusion en un seul commit.
- Aucun déploiement : le programme tourne en développement seulement.

## Documents

| Document | Présent |
|---|---|
| README | oui, [README.md](../README.md) |
| CHANGELOG | oui, [CHANGELOG.md](../CHANGELOG.md) |
| CONTRIBUTING | oui, [CONTRIBUTING.md](../CONTRIBUTING.md) |
| LICENSE | oui, MIT, [LICENSE](../LICENSE) |

## Points à surveiller

- Le README annonce encore « État : conception », alors que l'essentiel des fonctions est codé.
- Des mises à jour de dépendances proposées par Dependabot ont encore leur branche sur GitHub.
- Pas de contrôle des failles des dépendances en CI (relevé du 23/12/2026).
- Ports 8030 et 5175, aussi utilisés par StockLab.
- Les règles d'évaluation dépendent du texte définitif du programme national.

## Historique de la fiche

- 2026-12-28 : création.
