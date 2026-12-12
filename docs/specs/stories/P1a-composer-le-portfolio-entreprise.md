# P1a — Composer le portfolio entreprise

## Besoin

- Spécification G2 (portfolio de présentation, distinct du PAÉ, à partir de preuves reformulées pour un recruteur) et persona 9.
- Décision `2026-12-11-pae-en-trois-temps-et-validation-par-le-responsable-sae` : le portfolio pour les entreprises s'abstrait des SAÉ et présente des acquis plus génériques.
- Décision `2026-12-12-portfolio-entreprise-decoupage-et-reponses` : 1re des 3 PR ; preuves **validées** seulement ; chaque élément montre un titre et un texte reformulés, la compétence (ni codes d'AC, ni SAÉ) et les fichiers de la preuve choisis par l'étudiant.

## Ce qui change

- Nouvelle application `apps/presentation` :
  - `PresentationPortfolio` : l'étudiant, un titre (ex. « Candidature alternance »), une présentation libre ; un étudiant peut en avoir plusieurs (stage, alternance, poursuite d'études).
  - `PresentationItem` : une preuve validée de l'étudiant (au plus une fois par portfolio), un titre et un texte reformulés, un ordre, et les fichiers montrés (`TraceFile` des traces de la preuve).
- La compétence d'un élément est celle de la preuve (son PAÉ). Le portfolio se lit **groupé par compétence**, dans l'ordre du référentiel ; l'ordre des éléments se règle dans chaque compétence.
- Une preuve qui n'est plus validée (régression, nouvelle version) reste dans le portfolio, signalée à l'étudiant (« preuve plus validée »).
- **Lecture** : l'étudiant ; son référent PAÉ, son enseignant de PPP et le directeur des études (lecture seule ici ; commentaires en P1b). **Écriture** : l'étudiant seul. Les fichiers montrés sont lisibles par ces lecteurs.
- **Écran** : « Mon portfolio entreprise » (menu étudiant) : liste, création, éditeur (titre, présentation, ajout d'une preuve validée, reformulation, choix des fichiers, ordre, retrait).

## API

- `GET/POST /api/v1/presentations/`, `GET/PATCH/DELETE /api/v1/presentations/{uuid}/`.
- Actions `add-item` `{proof}`, `update-item` `{item, title, text, files}`, `move-item` `{item, position}`, `remove-item` `{item}`.
- Le document porte `competences` (compétence et ses éléments), `available_proofs` (preuves validées pas encore utilisées, pour l'étudiant) et `can_edit`.

## Tests

- `tests/presentation/test_presentation.py` : création et lecture ; preuve validée seulement, d'un autre étudiant refusée, doublon refusé ; reformulation et fichiers de la preuve seulement ; groupement par compétence et ordre ; preuve plus validée signalée ; lecteurs (référent, PPP, directeur) et étrangers (404) ; écriture refusée aux lecteurs ; fichiers lisibles par l'enseignant de PPP.
- Front : `PresentationPages.test.tsx`.
