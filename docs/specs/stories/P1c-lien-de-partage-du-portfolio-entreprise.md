# P1c — Lien de partage du portfolio entreprise, sans compte

## Besoin

- Spécification G3 : partager le portfolio de présentation par un lien en lecture seule, révocable, avec expiration. Persona 9 : un recruteur, un tuteur ou un maître d'apprentissage le consulte sans compte.
- Décision `2026-12-12-portfolio-entreprise-decoupage-et-reponses` : 3e et dernière PR ; jeton haché, expiration, révocation, compteur de vues ; accès hors CAS, donc revue de sécurité dédiée.

## Ce qui change

- `ShareLink` : portfolio, libellé (ex. « Entreprise Dupont »), **empreinte SHA-256** du jeton (le jeton n'est jamais stocké), expiration **obligatoire** (1 à 90 jours, 30 par défaut), révocation, nombre de vues et dernière vue, auteur.
- L'étudiant crée un lien : le jeton (aléatoire, 256 bits) n'est montré **qu'une fois**, à la création. Il révoque un lien ; il voit pour chacun son libellé, son expiration, ses vues et son état.
- **Page publique** `/partage/{jeton}`, hors de la coquille de l'application (aucune redirection vers le CAS) : le portfolio tel que l'export pour un recruteur (titre, nom de l'étudiant, présentation, éléments par compétence), et le téléchargement en PDF. `noindex`.
- **API publique** (`/api/v1/shared/{jeton}/…`, sans session, débit limité) : document, fichiers montrés et leurs vignettes, export. Elle ne sert **que** ce portfolio : les éléments dont la preuve est validée et leurs fichiers montrés ; jamais un autre fichier, ni commentaire, ni identifiant interne de l'étudiant. Un jeton inconnu, expiré ou révoqué donne la même réponse 404.
- En-têtes des réponses publiques : `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`, `X-Content-Type-Options: nosniff`.

## API

- `POST presentations/{uuid}/share/` `{label, days}` → le lien avec son `token` (une seule fois) ; `POST presentations/{uuid}/revoke-link/` `{link}` ; le document porte `links` (étudiant seulement).
- `GET shared/{token}/`, `GET shared/{token}/files/{sha}`, `GET shared/{token}/files/{sha}/thumb/{size}`, `GET shared/{token}/export/?as=` : `AllowAny`, sans authentification, débit limité (portée `shared`).

## Tests

- `tests/presentation/test_share_links.py` : création (jeton montré une fois, empreinte seule en base), durée bornée, lecteurs de l'équipe ne partagent pas ; lecture publique sans compte et compteur de vues ; seuls les éléments validés et fichiers montrés ; autre fichier, jeton inconnu, expiré, révoqué → 404 ; en-têtes ; export PDF/HTML ; suppression du portfolio.
- Front : `PresentationPages.test.tsx` (créer, copier, révoquer ; page publique sans `/me`).
