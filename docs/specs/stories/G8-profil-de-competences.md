# G8 — Modèle « profil de compétences » du portfolio entreprise

## Besoin

- Spécification G8 : un modèle « profil de compétences » (page web, CV de compétences) pour le portfolio de présentation.
- Décision `2026-12-12-g8-g9-decoupage-et-reponses` : 3e des 3 PR ; par compétence, les titres des éléments reformulés, puis les savoir-être ; **aucun niveau ni note** (l'évaluation institutionnelle reste dans le PAÉ) ; modèle choisi par portfolio et dans le lien de partage.

## Ce qui change

- `PresentationPortfolio.template` : `document` (le portfolio complet, par défaut) ou `profile` (profil de compétences). L'étudiant le choisit avec le titre et la présentation.
- **Profil de compétences** : nom, titre, présentation ; par compétence (ordre du référentiel), la liste des titres des éléments montrés ; puis, par savoir-être (ordre de la grille), la liste des titres de ses éléments montrés. Ni texte, ni fichier, ni code d'AC, ni SAÉ, ni niveau. Mise en page d'une page A4 (CV).
- **Exports** : `?template=document|profile` (par défaut celui du portfolio) ; profil en HTML, Markdown et PDF.
- **Lien de partage** : `ShareLink.template`, fixé à la création (par défaut celui du portfolio) ; la page publique et son export suivent le modèle du lien. Un lien en profil ne sert **aucun fichier** (404) : le profil n'en montre pas.
- **Écran** : choix du modèle dans l'en-tête du portfolio ; liens d'export pour les deux modèles ; modèle choisi à la création d'un lien et affiché dans la liste des liens ; page publique en mise en page « profil ».

## API

- `template` sur `presentations/` (lecture, `POST`, `PATCH`).
- `GET presentations/{uuid}/export/?as=…&template=…`.
- `POST presentations/{uuid}/share/` `{label, days, template}` ; `template` dans chaque lien.
- `GET shared/{token}/` porte `template` ; en profil, les éléments n'ont ni texte ni fichier.

## Tests

- `tests/presentation/test_profile.py` : choix du modèle (étudiant seul) ; export profil (titres, savoir-être, sans texte ni fichier ni AC) en HTML, Markdown ; paramètre `template` inconnu refusé ; lien en profil (document public sans texte ni fichier, fichiers 404, export en profil) ; lien en document par défaut.
- Front : `PresentationPages.test.tsx` (choix du modèle, lien en profil, page publique en profil).
