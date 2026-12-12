# G9a — Grille de savoir-être du département, étiquetage des traces

## Besoin

- Spécification G9 : l'étudiant étiquette ses traces avec des **savoir-être** d'une grille complémentaire définie par le département (ex. module d'intégration à l'université), utilisables seulement dans le portfolio de présentation, sans les mêler à l'évaluation des AC (apport de l'IUT de Mulhouse).
- Décision `2026-12-12-g8-g9-decoupage-et-reponses` : 1re des 3 PR ; grille définie par le directeur des études, liste simple (nom, description, ordre), archivage plutôt que suppression ; l'étudiant étiquette ses traces, y compris hors preuve.

## Ce qui change

- `SoftSkill` (application `presentation`) : département, nom, description, ordre, archivé le ; relation `traces` vers `Trace` (`trace.soft_skills`).
- **Grille** : le directeur des études crée, modifie, ordonne et archive les savoir-être de son département ; tout rôle du département et ses étudiants inscrits la lisent. Un savoir-être archivé n'est plus proposé, mais les étiquettes déjà posées restent.
- **Étiquetage** : sur la page d'une trace, l'étudiant propriétaire coche les savoir-être (actifs, du département de la situation de la trace). Qui lit la trace lit ses savoir-être. Les savoir-être n'apparaissent dans aucun écran d'évaluation.
- **Écran** : section « Grille de savoir-être » sur la page « Portfolios entreprise » du directeur ; section « Savoir-être » sur la page d'une trace.

## API

- `GET/POST /api/v1/soft-skills/` (`?department=CODE`, `?archived=true` pour voir aussi les archivés), `PATCH /api/v1/soft-skills/{uuid}/` (`name`, `description`, `order`, `archived`). Pas de suppression.
- `GET/PUT /api/v1/trace-soft-skills/{trace}/` `{soft_skills: [uuid]}` : lecture par qui lit la trace, écriture par son propriétaire.

## Tests

- `tests/presentation/test_soft_skills.py` : grille (création, ordre, archivage, droits : directeur seulement, autre département refusé, lecture par l'enseignant et l'étudiant inscrit, étranger rien) ; étiquetage (propriétaire, savoir-être actif du bon département, archivé ou d'un autre département refusé, étiquette archivée conservée, lecteur sans écriture, autre étudiant 404).
- Front : `SoftSkills.test.tsx`.
