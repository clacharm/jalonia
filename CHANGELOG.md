# Journal des changements

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).

Résumé tiré du journal Git le 28/12/2026. Le projet n'a pas encore de version publiée. Les numéros renvoient aux pull
requests.

## [Non publié]

### Ajouté

**Portfolio entreprise**

- Composition à partir de preuves validées, commentaires de l'équipe, exports et lien de partage sans compte (#61, #62, #63).
- Grille de savoir-être, modèle « profil de compétences » (#64, #65, #67, #69).

**PAÉ final**

- Demande, remise et déblocage ; composition en blocs, trame guidée ou libre (#53, #54, #57).
- Vue du jury, exports PDF, HTML et Markdown (#55, #56).
- Jurys, évaluation par compétence et note (#58, #59, #60).

**Preuves et évaluation**

- PAÉ par compétence, preuves à plusieurs traces, circuit de validation, retrait d'une validation (#21, #42, #43, #45).
- PAÉ vivant, avec les traces sous chaque apprentissage critique (#41).
- Évaluation des apprentissages critiques, co-évaluateurs, régressions (#22, #24).
- Grilles d'évaluation versionnées et film de la progression (#47, #48, #49).
- Export du PAÉ en HTML, Markdown et PDF (#31, #32).

**Situations et suivi**

- Situations, traces, public et enseignants d'une SAÉ (#18, #19, #28, #39).
- Carnet de suivi en Kanban et Gantt, planning initial figé (#40, #44, #46, #50).
- Équipes de projet et tableau partagé (#51, #52).

**Socle**

- Backend Django, interface React, connexion CAS, rôles limités à un périmètre (#3, #4, #11, #14).
- Référentiel GEII, modifiable dans le site (#16, #27).
- Import des étudiants en CSV et Excel, client ScoDoc 9 en lecture seule (#17, #26, #34).
- Données et guide de démonstration (#23, #33, #66, #71).
- Contrôle des secrets avant commit et CI GitHub Actions (#1, #5).
- Proposition de synchronisation PAÉ / SAÉ (#75).

### Modifié

- **Praxeo devient Jalonia** (#76).
- Django 6.1 et React Router 8 (#8, #10).

### Corrigé

- Accès aux pages Grilles et Régressions, message clair quand une évaluation est vide (#70).
- Défauts relevés pendant la répétition de la démonstration (#25).
