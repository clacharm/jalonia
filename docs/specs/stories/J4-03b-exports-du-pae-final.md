# J4-03b — Exports du PAÉ final : PDF, HTML, Markdown

## Besoin

- Le PAÉ final se télécharge, pour le lire hors du site, l'archiver ou le transmettre au jury.
- Décision `2026-12-12-j4-03-vue-jury-et-exports-decoupage` : exports PDF (Gotenberg), HTML et Markdown, dans les deux présentations (trame de l'étudiant, vue jury) ; un PAÉ final remis s'exporte depuis l'instantané de sa remise.

## Ce qui change

- **Une seule matière** : l'export part des parties que montre l'écran (`FinalPortfolioSerializer`), donc de l'instantané pour un document remis et de l'état actuel sinon ; la vue jury vient de `apps/finals/jury.py`. Ce qui est exporté est ce qui est affiché.
- **Trois mises en forme** (`apps/finals/templates/finals/`), et un seul rendu des blocs (`_block.html`, `_block.md`) :
  - trame guidée : AC du niveau ouvert avec leur état, preuves, synthèse selon les 5 critères, compléments ;
  - trame libre : les blocs dans l'ordre de l'étudiant ;
  - vue jury : tableau des AC (état, preuves P1, P2… ou « aucune preuve »), preuves numérotées, 5 critères (« non rédigé » si une réponse manque), compléments.
- **En-tête** : titre de la demande, étudiant, état (remis le…, ou en cours), présentation, date d'export ; pour un document remis, « tel que remis le … ».
- **PDF** : comme l'export du PAÉ (décision `2026-12-11-export-pdf-par-gotenberg`) : le HTML est envoyé à Gotenberg avec les images jointes par leur nom (images des blocs, images des traces et des preuves), sans aucune URL à charger ; chaque image n'est jointe qu'une fois. Service absent ou en échec : 503 avec un message.
- **HTML et Markdown** : les images sont citées par leur légende, pas intégrées ; le texte saisi est rendu inerte en Markdown (filtres `md`, `md_block`).
- **Écran** : sur chaque PAÉ final, « Exporter » en page web (HTML), texte (Markdown) et document PDF, dans la présentation affichée. Le bouton PDF de l'export du PAÉ (`PdfExport`) reçoit maintenant l'URL à télécharger.

## API

- `GET finals/{uuid}/export/?as=html|markdown|pdf&view=template|jury` : même visibilité que le PAÉ final ; `as` vaut `html` par défaut, `view` vaut `template`. Format ou présentation inconnus : 400.
- Nom du fichier : `pae-final-<étudiant>.<ext>`, ou `pae-final-jury-<étudiant>.<ext>` pour la vue jury.

## Hors périmètre

- Trames frise et carte mentale (rendu en JavaScript) : plus tard.
- Modifier une demande depuis l'écran : J4-03c.

## Tests

- `tests/finals/test_export.py` : HTML et Markdown en trame guidée, libre et vue jury ; document remis exporté depuis l'instantané après une modification de la preuve ; échappement du Markdown ; qui peut exporter ; PDF avec images jointes une fois et citées par leur nom ; service PDF absent ; paramètres inconnus.
- Front : `FinalsPages.test.tsx`, liens d'export qui suivent la présentation affichée.
