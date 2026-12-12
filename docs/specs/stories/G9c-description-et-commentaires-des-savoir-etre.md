# G9c — Description des savoir-être exportée, commentaires de l'équipe sur les savoir-être

## Besoin

- Décision `2026-12-12-g8-g9-choix-valides-par-l-utilisateur` : l'utilisateur valide les choix de G9a, G9b et G8, et répond oui à deux questions ouvertes :
  - 10 : la **description** d'un savoir-être est exportée pour un recruteur ;
  - 11 : l'équipe **commente** aussi les éléments de savoir-être du portfolio entreprise.

## Ce qui change

- **Description** : sous le nom du savoir-être dans l'export du portfolio complet (HTML, Markdown, PDF) et sur la page du lien de partage en portfolio complet. Le profil de compétences reste limité aux titres (description vide dans le document public).
- **Commentaires** : `PresentationComment` porte sur un élément de preuve **ou** un élément de savoir-être (`soft_skill_item`, contrainte `presentation_comment_one_target` ; migration `presentation.0007`). Mêmes règles que pour les preuves : l'équipe qui lit le portfolio commente, l'étudiant marque traité, jamais exporté.

## API

- `POST presentations/{uuid}/comment/` `{item | soft_skill_item, text}` : exactement l'un des deux.
- Chaque élément de savoir-être porte `comments`.
- `GET shared/{token}/` : `description` sur chaque savoir-être.

## Tests

- `tests/presentation/test_soft_skill_items.py` : description dans les exports et le lien ; commentaire de l'équipe (étudiant refusé, cible unique, élément inconnu refusé), marqué traité, jamais exporté.
- Front : `PresentationPages.test.tsx` (commentaire sur un savoir-être, description sur la page publique).
