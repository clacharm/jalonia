# J4-03c — Modifier une demande de PAÉ final depuis l'écran

## Besoin

- Le directeur des études corrige une demande déjà faite : titre, consignes, échéance, trame ; et les compétences demandées tant que personne n'a commencé. L'API `PATCH final-requests/{uuid}/` existait (J4-01) sans écran.
- Découpage validé par l'utilisateur : décision `2026-12-12-j4-03-vue-jury-et-exports-decoupage`. Choix de détail de l'agent, à faire valider : décision `2026-12-12-j4-03c-modifier-une-demande-choix-de-l-agent`.

## Ce qui change

- **Carte de la demande** (page « PAÉ finaux ») : les consignes s'affichent ; « Modifier la demande » ouvre un formulaire pré-rempli (titre, échéance, trame, consignes), pour qui peut la modifier (`can_edit` : directeur des études).
- **Compétences demandées** : modifiables tant qu'aucun étudiant n'a ouvert son PAÉ final ; ensuite le formulaire l'explique et ne les propose plus. La demande porte `started`.
- **Trame imposée après coup** : les PAÉ finaux en cours prennent la trame imposée (rien n'est perdu) ; un PAÉ final remis garde la sienne. Le formulaire le signale avant l'enregistrement. Revenir à « au choix » ne change la trame de personne.
- **Échéance** : envoyée seulement si elle change ; les étudiants débloqués gardent leur échéance propre.

## API

- `GET final-requests/` et `GET final-requests/{uuid}/` : nouveau champ `started` (annoté par la vue).
- `PATCH final-requests/{uuid}/` : passer `templates` à `guided` ou `free` aligne `template` des PAÉ finaux en cours de la demande.

## Tests

- `tests/finals/test_finals.py::test_trame_imposee_apres_coup` : `started`, alignement des documents en cours, document remis inchangé, retour à « au choix ».
- `FinalsPages.test.tsx` : modification d'une demande commencée (pas de compétences, avertissement de trame, charge utile) et d'une demande pas encore ouverte (compétences, échéance).
