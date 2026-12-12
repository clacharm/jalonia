# J4-03a — Vue jury du PAÉ final, lue depuis la remise

## Besoin

- Le jury lit chaque PAÉ final de la même façon, quelle que soit la trame choisie par l'étudiant : compétence par compétence, AC par AC, avec les preuves qui les couvrent.
- Ce qu'il lit doit être ce qui a été remis, même si une preuve est dévalidée ou une trace modifiée ensuite.
- Décision `2026-12-12-j4-03-vue-jury-et-exports-decoupage` (réponses de l'utilisateur) : 3 PR (vue jury, exports, modification d'une demande) ; seules les preuves placées dans le document ; un PAÉ final remis se lit depuis son instantané.

## Ce qui change

- **Lecture depuis la remise** : un PAÉ final remis est servi depuis l'instantané de sa dernière remise (`FinalEvent.snapshot`), et non plus depuis ses blocs actuels. Le document porte `read_from` (`snapshot` ou `live`) et `snapshot_at`. Un PAÉ final en cours, ou débloqué, se lit dans son état actuel. Un instantané qui n'a pas la forme en blocs (remise antérieure à J4-02) est ignoré : le document est alors lu dans son état actuel.
- **Vue jury** (`apps/finals/jury.py`), calculée pour chaque partie à partir des parties sérialisées, instantané ou état actuel, par le même code :
  - les preuves du document, numérotées dans l'ordre où elles apparaissent ;
  - chaque AC de la partie avec les preuves qui le couvrent (une preuve couvre les AC qu'elle déclare) ; le nombre d'AC couverts ;
  - les 5 critères dans l'ordre du PN, avec la réponse de l'étudiant ou rien ;
  - les autres blocs (titres, textes, citations, traces, images), en compléments, dans l'ordre de l'étudiant.
  La vue jury ne copie rien : elle désigne les blocs par leur identifiant et les AC par leur code.
- **Écran** : une bascule « Trame de l'étudiant / Vue jury » sur chaque PAÉ final. En vue jury :
  - un tableau des AC : code, énoncé, état à la remise, preuves (P1, P2…) ou « aucune preuve », signalé ;
  - « N AC sur M couverts par une preuve » ;
  - les preuves numérotées, puis la synthèse selon les 5 critères (« non rédigé » si une réponse manque), puis les compléments ;
  - rien n'y est modifiable.
- Un PAÉ final remis affiche « Document tel que remis le … ».

## API

- `GET finals/{uuid}/` et la liste : chaque partie porte `jury` (`proofs`, `outcomes[{code, proofs}]`, `covered`, `criteria[{criterion, block}]`, `complements`) ; le document porte `read_from` et `snapshot_at`.
- L'instantané d'une remise ne garde pas la vue jury : elle se recalcule à la lecture.

## Hors périmètre

- Exports du PAÉ final (PDF, HTML, Markdown) : J4-03b.
- Modifier une demande de PAÉ final depuis l'écran : J4-03c.
- Évaluation par le jury (5 critères, A / NA, note, texte) : J4-04.
- Les fichiers d'une trace ou d'une preuve citée dans un instantané restent lisibles tant que le bloc existe (règle `final_file_referent`) : c'est le cas d'un document remis, qui ne se modifie plus sauf déblocage.

## Tests

- `tests/finals/test_jury.py` : vue jury d'un document en cours (AC couverts, preuves numérotées, critères dans l'ordre, compléments) ; document remis servi depuis l'instantané, même après la dévalidation de la preuve et la modification de la trace ; retour à l'état actuel après un déblocage ; instantané sans blocs ignoré.
- Front : `FinalsPages.test.tsx`, bascule vers la vue jury, AC sans preuve signalé, mention de la remise.
