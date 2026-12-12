# J4-04c — Note du jury, et évaluation publiée dans les exports

## Besoin

- Spécification E4 et E6 : le jury rend une **note** si le département l'a activée (barème et coefficient paramétrables) ; si le département a configuré une **note minimale**, une note incohérente avec la décision déclenche un **avertissement**. G1 : le PAÉ final s'exporte avec son évaluation une fois publiée.
- Décision `2026-12-12-j4-04-jury-decoupage-et-reponses` : 3e et dernière PR de J4-04 ; pas de note en semestre impair.

## Ce qui change

- **Réglage du département** (`Department.settings["jury_grade"]`, lu par `apps/finals/grading.py`) : note activée ou non, barème (note maximale, 20 par défaut), coefficient (1 par défaut), note minimale facultative. Le directeur des études le règle depuis la page « PAÉ finaux » (section « Note du jury »).
- **Saisie** : quand la note est activée et en semestre pair, le formulaire d'évaluation a un champ « Note sur N » ; la note est comprise entre 0 et le barème. Elle est obligatoire pour publier. En semestre impair, aucune note.
- **Avertissement** (non bloquant) : avec une note minimale, une décision A avec une note inférieure au minimum, ou NA avec une note au moins égale au minimum, affiche « Note et décision incohérentes : … » dans le formulaire et sur l'évaluation.
- **Lecture** : l'évaluation porte `grade` et `warning` ; le PAÉ final porte `grade_rule` (réglage en vigueur, ou `null` si la note n'est pas activée).
- **Exports** (HTML, Markdown, PDF ; trame et vue jury) : sous chaque compétence, l'évaluation **publiée** du jury (décision, note sur le barème et coefficient, critères avec leur niveau et leurs axes, texte, date et auteur de la publication). Un brouillon n'est jamais exporté.

## API

- `GET /api/v1/departments/{code}/jury-grade` : tout rôle du département ; `PUT` (`{enabled, scale, coefficient, minimum}`) : directeur des études. Vue ajoutée à `UNSCOPED_VIEWS_ALLOWED` (réglage du département, sans modèle à filtrer).
- `POST finals/{uuid}/assess/` accepte `grade` (nombre ou `null`).

## Tests

- `tests/finals/test_jury_grade.py` : réglage (lecture, écriture réservée au directeur, validation) ; note refusée si désactivée ou en semestre impair, hors barème ; obligatoire pour publier si activée ; avertissement d'incohérence ; export de l'évaluation publiée et pas du brouillon.
- Front : `FinalsPages.test.tsx`, le directeur règle la note ; le jury saisit la note et voit l'avertissement.
