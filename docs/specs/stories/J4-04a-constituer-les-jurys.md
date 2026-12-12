# J4-04a — Constituer les jurys et leur affecter les PAÉ finaux

## Besoin

- Spécification E7 : le directeur des études constitue les jurys et leur affecte les PAÉ finaux. Plan technique : un membre de jury ne voit **que** les PAÉ finaux qui lui sont affectés, tels que remis (instantané).
- Décision `2026-12-12-j4-04-jury-decoupage-et-reponses` (réponses de l'utilisateur) : 3 PR ; celle-ci est la première. L'évaluation (J4-04b) et la note (J4-04c) suivent.

## Ce qui change

- **Jury** (`apps/finals`, modèle `Jury`) : rattaché à une demande de PAÉ final ; nom, date limite d'évaluation (facultative). Le directeur des études le crée, le renomme, le supprime.
- **Membres** : choisis parmi les personnels du département (un rôle en vigueur dans le département), comme les enseignants d'une SAÉ. Chaque membre reçoit le rôle `jury_member` de périmètre `jury` (déjà déclaré dans `apps/authz/roles.py`) ; retirer un membre ou supprimer le jury retire ce rôle.
- **Affectation** : le directeur affecte au jury des étudiants de la demande ; leur PAÉ final est créé au besoin (comme à la première consultation). Un PAÉ final a au plus un jury (`FinalPortfolio.jury`) : l'affecter à un autre jury de la même demande l'y déplace. Il peut être retiré du jury.
- **Lecture par le jury** : un membre voit les PAÉ finaux affectés à ses jurys **remis** seulement, lus depuis l'instantané (J4-03a), avec la vue jury et les exports ; il lit aussi leurs images et les fichiers de leurs traces. Débloqué, un PAÉ final sort de la file jusqu'à sa nouvelle remise. Un membre ne voit rien d'autre de l'étudiant.
- **Écran** :
  - page « PAÉ finaux », carte d'une demande : section « Jurys » (créer, membres, affectation des étudiants, retirer), et colonne « Jury » dans la liste des étudiants ;
  - section « Mes jurys » pour un membre de jury : chaque jury, sa date limite et ses PAÉ finaux (étudiant, remis le…, lien), ceux pas encore remis signalés comme tels.

## API

- `GET/POST /api/v1/juries/`, `GET/PATCH/DELETE /api/v1/juries/{uuid}/` : le directeur voit les jurys de son département ; un membre, les siens. Champs : `request`, `name`, `deadline`, `members`, `finals` (étudiant, état, remis le, lisible), `candidates` (personnels proposables, pour qui peut modifier), `can_edit`. Filtre `?request=`.
- `PUT /api/v1/juries/{uuid}/members/` `{members: [uuid]}` : fixe la liste des membres.
- `POST /api/v1/juries/{uuid}/assign/` `{students: [uuid]}` et `POST …/unassign/` `{final: uuid}`.
- La liste des étudiants d'une demande (`roster`) porte le jury de chacun (`jury`, `jury_name`).

## Hors périmètre

- Évaluer (5 critères, A / NA, texte, publication) : J4-04b.
- Note du jury (activée, barème, coefficient, note minimale) et évaluation dans les exports : J4-04c.

## Tests

- `tests/finals/test_juries.py` : création réservée au directeur ; membres choisis parmi les personnels (rôle `jury_member` posé, puis retiré) ; affectation (PAÉ final créé, déplacé d'un jury à l'autre, retiré) ; un membre voit seulement les PAÉ finaux remis de ses jurys, lus depuis l'instantané, et leurs fichiers ; rien des autres étudiants ; débloqué, le PAÉ final sort de sa file ; suppression du jury.
- Front : `FinalsPages.test.tsx`, le directeur crée un jury et lui affecte des étudiants ; un membre voit sa file.
