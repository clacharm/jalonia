# P1b — Lecture par l'équipe, commentaires, exports du portfolio entreprise

## Besoin

- Persona 5 (enseignant de PPP) : aider l'étudiant à reformuler ses preuves pour un recruteur. Spécification G3 : fournir le portfolio de présentation en PDF.
- Décision `2026-12-12-portfolio-entreprise-decoupage-et-reponses` : 2e des 3 PR ; le référent PAÉ et l'enseignant de PPP lisent et commentent ; exports PDF, HTML, Markdown.

## Ce qui change

- **Menu** : « Portfolios entreprise » pour le référent PAÉ, l'enseignant de PPP et le directeur des études ; la page liste les portfolios des étudiants suivis, avec leur nom.
- **Commentaires** (`PresentationComment`) : sur chaque élément, un lecteur de l'équipe (référent PAÉ, enseignant de PPP, directeur) laisse un commentaire pour aider à la reformulation. L'étudiant les lit et marque chacun comme traité. L'étudiant ne commente pas son propre portfolio. Les commentaires ne sont jamais exportés.
- **Exports** HTML, Markdown, PDF (Gotenberg) : titre, étudiant, présentation, puis par compétence les éléments (titre, texte, images montrées, noms des autres fichiers). Ni code d'AC, ni SAÉ, ni commentaire. Un élément dont la preuve n'est plus validée n'est pas exporté.

## API

- `POST presentations/{uuid}/comment/` `{item, text}` : un lecteur de l'équipe ; 403 pour l'étudiant.
- `POST presentations/{uuid}/resolve-comment/` `{comment}` : l'étudiant.
- `GET presentations/{uuid}/export/?as=html|markdown|pdf` : tout lecteur ; 503 si le PDF est indisponible.
- Chaque élément porte `comments` (auteur, texte, date, traité le) ; le document porte `can_comment`.

## Tests

- `tests/presentation/test_comments_and_export.py` : commentaire par l'enseignant de PPP, refusé à l'étudiant et à un étranger (404) ; traité par l'étudiant seulement ; exports HTML et Markdown sans AC, SAÉ ni commentaire ; élément d'une preuve plus validée absent ; format inconnu refusé.
- Front : `PresentationPages.test.tsx` (commenter, marquer traité, liens d'export, menu de l'équipe).
