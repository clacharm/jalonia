# M9 — Démonstration

Tranche MVP, dernière story (plan technique, « Tranche MVP de démonstration »).

## Récit

En tant qu'**enseignant qui présente Jalonia à l'équipe** (janvier 2027), je veux
une base de démonstration prête en une commande et un guide pas à pas, pour
dérouler le parcours complet (étudiant, enseignant, directeur) sans préparation
à la main.

## Périmètre

- Commande `uv run python manage.py demo_data [--operateur IDENTIFIANT]` :
  - **refusée si `DEBUG` est faux** : elle ne tourne jamais en production ;
  - **rejouable** : une seconde exécution ne crée rien de plus ;
  - charge le référentiel GEII s'il manque et crée le département GEII ;
  - importe 30 étudiants factices de S1 (NIP `99000101` à `99000130`, courriels
    `example.org`) depuis `apps/demo/data/etudiants.csv` ;
  - crée cinq comptes d'équipe factices, sans mot de passe utilisable (on les
    rejoint par « Changer de compte (dév.) ») : direction, responsables des deux
    SAÉ, responsable de la compétence « Vérifier », référente PAÉ du TD1 ;
  - crée deux SAÉ de S1 (1.01 Concevoir, 1.02 Vérifier) ;
  - remplit le travail de trois étudiants **en passant par l'API**, donc avec
    les mêmes contrôles que l'interface :
    - Franck Barthelemy : situation personnelle, 6 traces (photo, PDF, lien,
      texte), 3 preuves, positionnements, évaluation publiée en SAÉ 1.02 ;
    - Édouard Richard : 2 traces, 1 preuve, évaluation en brouillon en SAÉ 1.01 ;
    - Marcelle Breton : 1 trace non contextualisée ;
  - `--operateur` donne à un compte existant les droits de super-utilisateur et
    le rôle de directeur, pour qu'il puisse changer de compte pendant la démo.
- **Parcours de bout en bout testé** (API) sur la base de démonstration :
  dépôt et contextualisation d'une trace, preuve, positionnement, évaluation et
  publication par le responsable de SAÉ, retour visible dans le PAÉ, fiche de
  l'étudiant vue par la direction.
- Guide de démonstration `docs/guide/demo.md` : préparation, comptes, scénario
  minuté, points à faire remarquer, remise à zéro.

## Critères d'acceptation

1. Sans `DEBUG`, la commande échoue avec un message clair et n'écrit rien.
2. Sur une base vide (migrée), elle produit les données décrites ci-dessus.
3. Relancée, elle ne crée aucun doublon (mêmes comptes, traces, preuves,
   évaluations, positionnements).
4. `--operateur` sur un compte inconnu échoue sans rien écrire.
5. Le parcours de bout en bout passe sur la base produite par la commande.
6. Aucune donnée réelle : NIP `99…`, `example.org`, noms tirés au hasard.

## Hors périmètre

Remise à zéro automatique de la base (le guide donne la marche à suivre),
parcours navigateur automatisé (Playwright), données de démo pour d'autres
départements.
