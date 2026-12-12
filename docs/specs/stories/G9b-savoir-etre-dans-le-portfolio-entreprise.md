# G9b — Savoir-être dans le portfolio entreprise, ses exports et le lien de partage

## Besoin

- Spécification G9 : les savoir-être étiquetés sur les traces servent **seulement** au portfolio de présentation, jamais à l'évaluation des AC.
- Décision `2026-12-12-g8-g9-decoupage-et-reponses` : 2e des 3 PR ; le portfolio entreprise regroupe les traces étiquetées par savoir-être, et l'étudiant choisit celles à montrer.

## Ce qui change

- `PresentationSoftSkillItem` (application `presentation`) : portfolio, savoir-être, trace, titre et texte reformulés, fichiers montrés (pris parmi ceux de la trace), ordre dans le savoir-être. Une trace n'apparaît qu'une fois par savoir-être d'un portfolio.
- **Composer** : sous la section « Savoir-être » du portfolio, l'étudiant ajoute une de **ses** traces étiquetée de ce savoir-être (non supprimée) ; le titre de la trace est repris, à reformuler pour un recruteur ; il écrit un texte facultatif, coche les fichiers à montrer, ordonne, retire.
- **Montré** : un élément de savoir-être n'est montré (exports, lien de partage) que si sa trace n'est pas supprimée et porte encore l'étiquette. Sinon l'étudiant voit un avertissement (« Cette trace ne porte plus ce savoir-être »). Un savoir-être archivé reste montré : l'étiquette posée reste valable.
- **Ordre** : les savoir-être dans l'ordre de la grille du département, après les compétences.
- **Lecture** : l'équipe qui lit le portfolio (référent PAÉ, enseignant de PPP, directeur) lit la section et ses fichiers montrés. Pas de commentaire de l'équipe sur ces éléments pour l'instant.
- **Exports** (HTML, Markdown, PDF) et **lien de partage** : section « Savoir-être », par savoir-être son nom, puis titre, texte et fichiers de chaque élément montré. Ni nom de SAÉ, ni titre d'origine de la trace. Le lien sert aussi les fichiers montrés de ces éléments, et aucun autre.

## API

- Le document `presentations/{uuid}/` porte `soft_skills` (groupes `{soft_skill, items}`) et, pour l'étudiant, `available_soft_skill_traces` (`{soft_skill, trace, title}` : traces étiquetées pas encore ajoutées).
- `POST presentations/{uuid}/add-soft-skill-item/` `{soft_skill, trace}`, `update-soft-skill-item/` `{item, title, text, files}`, `move-soft-skill-item/` `{item, position}`, `remove-soft-skill-item/` `{item}`.
- `GET shared/{token}/` porte `soft_skills` (`{name, items: [{title, text, files}]}`).

## Tests

- `tests/presentation/test_soft_skill_items.py` : ajout (trace de l'étudiant, étiquetée, non supprimée ; trace d'un autre étudiant, non étiquetée, doublon refusés) ; reformulation et fichiers (fichier d'une autre trace refusé) ; ordre ; retrait ; avertissement quand l'étiquette est retirée ; lecture par l'équipe et ses fichiers ; exports ; lien de partage (section, fichiers montrés, fichier non montré ou étiquette retirée → 404).
- Front : `SoftSkills.test.tsx` (ajouter, reformuler, page publique).
