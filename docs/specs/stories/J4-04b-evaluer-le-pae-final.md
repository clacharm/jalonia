# J4-04b — Évaluer le PAÉ final : 5 critères, décision A / NA, texte

## Besoin

- Spécification E4 : en semestre pair, le jury évalue chacun des 5 critères (résultat, démarche, justification, retour critique, capacité d'adaptation) sur l'échelle NACQ → dépassé avec la règle d'axes, puis rend une décision A / NA et un texte. L'évaluation n'est visible de l'étudiant qu'une fois publiée.
- Décision `2026-12-12-j4-04-jury-decoupage-et-reponses` (réponses de l'utilisateur) : une évaluation **par compétence** ; **commune** aux membres du jury (brouillon partagé, publiée une fois) ; **semestre impair** : critères et texte, sans décision A / NA ni note.

## Ce qui change

- **Modèles** (`apps/finals`) : `FinalAssessment`, une par partie du PAÉ final (compétence) : jury, décision (`A`, `NA` ou vide), texte, publication (date, auteur) ; `FinalCriterionRating`, une par critère : niveau (NACQ, en cours, acquis, dépassé) et axes d'amélioration (liste de textes).
- **Qui évalue** : les membres du jury auquel le PAÉ final est affecté, une fois le PAÉ final remis. Le brouillon est commun : chaque membre le complète ; l'un d'eux le publie. Une évaluation publiée ne se modifie plus.
- **Publier** (`apps/finals/assessment.py`), tout ou rien :
  - les 5 critères sont évalués ;
  - chaque critère a le nombre d'axes de la règle du département (`axes_rule` : par défaut 2 à 3 pour NACQ, 2 en cours, 1 acquis, 0 dépassé) ;
  - semestre pair : décision A ou NA obligatoire ; semestre impair : aucune décision ;
  - un texte (appréciation, conseil) est obligatoire (choix de l'agent : le texte est ce que l'étudiant lit en premier).
- **Lecture** : les membres du jury voient le brouillon et l'évaluation publiée ; l'étudiant, son référent PAÉ et le directeur la voient une fois publiée. Chaque partie du PAÉ final porte son `assessment` (ou `null`) ; le document porte `can_assess` et `decides` (semestre pair).
- **File du jury** : chaque PAÉ final indique le nombre de compétences évaluées (publiées) sur le nombre de parties.
- **Écran** : sous chaque compétence du PAÉ final (dans les deux présentations), une section « Évaluation du jury » :
  - pour un membre du jury : un formulaire (niveau et axes par critère, avec le nombre d'axes attendu ; décision en semestre pair ; texte), « Enregistrer le brouillon », puis « Publier » avec confirmation ;
  - pour les autres : l'évaluation publiée, ou rien.

## API

- `POST finals/{uuid}/assess/` `{part, criteria: [{criterion, level, axes}], decision, text}` : enregistre le brouillon commun (crée ou complète).
- `POST finals/{uuid}/publish-assessment/` `{part}` : publie, après les contrôles ci-dessus.
- Chaque action renvoie le PAÉ final.

## Hors périmètre

- Note du jury (activée, barème, coefficient, note minimale avec avertissement) et évaluation publiée dans les exports : J4-04c.
- Plan d'action de l'étudiant à partir des axes (D10) : plus tard.

## Tests

- `tests/finals/test_final_assessment.py` : seul un membre du jury évalue, une fois le PAÉ final remis ; brouillon commun à deux membres ; contrôles de publication (critères, axes, décision en pair, pas de décision en impair, texte) ; publication unique, puis plus de modification ; visibilité (étudiant après publication seulement, autre jury jamais) ; file du jury (compétences évaluées).
- Front : `FinalsPages.test.tsx`, un membre évalue et publie ; l'étudiant lit l'évaluation publiée.
