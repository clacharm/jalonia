# Guide de démonstration

> Pour présenter Jalonia à l'équipe pédagogique (tranche MVP, janvier 2027).
> Durée : 30 à 40 minutes, questions comprises. Toutes les données sont
> factices.

## 1. Préparer (la veille)

Sur le poste de démonstration, en suivant la section « Développement » du
[README](../../README.md) :

```bash
docker compose --env-file .env -f docker/compose.dev.yml up -d
uv sync && uv run python manage.py migrate
uv run python manage.py createsuperuser          # votre compte de présentateur, si besoin
uv run python manage.py demo_data --operateur <votre identifiant>
uv run python manage.py runserver 8030           # terminal 1
uv run python manage.py db_worker                # terminal 2 (vignettes des photos)
cd frontend && npm ci && npm run dev             # terminal 3 → http://localhost:5175
```

`demo_data` ne fonctionne qu'en développement (`DEBUG`) et peut être relancée
sans risque : elle complète ce qui manque et ne crée aucun doublon.
`--operateur` fait de votre compte un super-utilisateur, le directeur des
études du GEII (ce qui ouvre « Changer de compte (dév.) ») et le **référent
PAÉ du TD3**, le groupe de Nathan Lambert : vous suivez son PAÉ et son
portfolio entreprise, que vous pouvez commenter.

Connexion : http://localhost:5175/admin/ avec votre compte, puis revenir sur
http://localhost:5175/. Ouvrir à l'avance un second onglet sur
http://localhost:5175/auth/dev/ pour changer de compte vite.

## 2. Ce que contient la base

| Compte | Qui | Ce qu'il voit et fait |
|---|---|---|
| `demo.direction` | Isabelle Fournier, directrice des études GEII | Tous les étudiants, les situations, les évaluations publiées |
| `demo.sae101` | Julien Fabre, responsable de la SAÉ 1.01 | Évalue les AC visés par la SAÉ 1.01 |
| `demo.sae102` | Nadia Benali, responsable de la SAÉ 1.02 | Évalue les AC visés par la SAÉ 1.02 |
| `demo.verifier` | Thomas Roux, responsable de la compétence « Vérifier » | Évalue les AC de « Vérifier » pour tout le département, tranche leurs régressions |
| `demo.referent` | Hélène Mercier, référente PAÉ du TD1 | Suit le PAÉ des étudiants du TD1 |
| `demo.sae301` | Claire Dumas, responsable de la SAÉ 3.01 (BUT2) | Évalue les AC de niveau 2 visés par la SAÉ 3.01 |
| `demo.tp301` | Inès Bertrand, enseignante de TP de la SAÉ 3.01 | Évalue et suit les étudiants de la SAÉ 3.01, sans pouvoir la modifier ; voit leurs PAÉ |
| `demo.sae302` | Karim Haddad, responsable de la SAÉ 3.02 ESE | Évalue « Implanter » ; SAÉ réservée au TP3A et à Théo Guérin |
| `demo.admin` | Marc Lefèvre, administrateur | Modifie le référentiel dans le site (ajouts locaux) |
| 30 étudiants de S1 | NIP `99000101` à `99000130`, groupes TD1 / TD2 | Déposent, contextualisent, prouvent, se positionnent |
| 6 étudiants de S3, parcours ESE | NIP `99000201` à `99000206`, TD3 (TP3A / TP3B) | Niveau 2 ouvert, PAÉ « Implanter » |

Les comptes d'équipe n'ont pas de mot de passe : on les rejoint par
« Changer de compte (dév.) ».

La directrice a défini la **grille de savoir-être** du département (travail en
équipe, rigueur, autonomie, communication) : page **Portfolios entreprise**.
Nathan, Franck et Lorraine en ont étiqueté des traces.

L'administrateur a ajouté trois **situations professionnelles locales** (SP1.1,
SP2.1, SP4.1) : elles portent le badge « ajout local » dans le référentiel et
sont reliées à des traces.

Cinq étudiants ont déjà du travail. Pour un aperçu complet, ouvrir d'abord
**Nathan Lambert** (BUT2), puis **Lorraine Vidal** et **Franck Barthelemy** (BUT1).

- **Nathan Lambert** (`99000201`, S3, parcours ESE), le profil le plus riche :
  - 5 traces avec photos ou PDF (schéma, comparatif, plan de tests, courbe sur
    24 h, mise en service), reliées aux AC de niveau 2, aux CE et aux
    situations professionnelles ;
  - 5 preuves dans 3 PAÉ (Concevoir, Vérifier, Implanter), dont une incomplète.
    La preuve « Vérifier la station » réunit deux traces de deux SAÉ : le plan
    de tests (SAÉ 3.01) et la mise en service (SAÉ 3.02) ; elle est **validée**
    par Inès Bertrand. Le comparatif des microcontrôleurs est **soumis**, et la
    mise en service est **à retravailler** (motif de Karim Haddad) ;
  - un carnet de suivi dans la SAÉ 3.01 (onglet « Mon carnet ») : 7 tâches
    réparties en à faire, en cours, fait, et une piste abandonnée (liaison LoRa).
    En vue **Gantt**, on y lit le prévu et le réel : le plan de tests a fini
    avec 7 jours de retard sur le **planning initial** (figé le 22 septembre),
    et les traces sont posées sur les barres ;
  - 3 évaluations publiées (23 octobre, 27 novembre, 4 décembre) : AC21.01
    passe de « en cours » à « acquis », AC24.02ESE est « dépassé » ;
  - AC22.01, acquis en octobre puis redescendu en décembre : **régression
    annulée** par le responsable de « Vérifier », le niveau acquis reste ;
  - 3 positionnements, dont un écart avec l'évaluation (AC21.02).
  - un **portfolio entreprise**, « Candidature en alternance : technicien
    d'essais » : la preuve validée, reformulée pour un recruteur, puis une
    section **Savoir-être** (Rigueur, Autonomie, Communication) faite de ses
    traces étiquetées, reformulées elles aussi ; une trace étiquetée
    « Autonomie » reste disponible pour l'ajouter en direct ;
  - un **PAÉ final du S3** commencé (échéance quatre semaines après le
    chargement) : dans la partie « Vérifier », la preuve validée et les
    critères « Résultat » et « Démarche » ;
  - Limite : pas d'historique de BUT1 (les AC de niveau 1 sont « non évalués »).
- **Lorraine Vidal** (`99000105`, S1) : 4 traces (PDF, photo du tableau,
  oscilloscope) reliées aux AC, aux CE et aux situations professionnelles,
  4 preuves complètes, une évaluation publiée (deux AC acquis, un en cours,
  axes de progrès), et un écart de positionnement sur AC11.03.

- **Franck Barthelemy** (`99000101`) :
  - une situation personnelle, « Club robotique de l'IUT » ;
  - 6 traces : une photo de prototype, une analyse fonctionnelle en PDF, un
    journal, une capture d'oscilloscope, un lien vers une fiche technique et
    une trace de la situation personnelle ;
  - 3 preuves, dont une incomplète (analyse « prouver » non terminée) ;
  - une évaluation publiée en SAÉ 1.02 : AC12.01 acquis, AC12.02 en cours,
    deux axes d'amélioration ;
  - il s'estime « acquis » sur AC12.02 : le PAÉ affiche l'écart.
- **Édouard Richard** (`99000102`) : 2 traces, 1 preuve, une évaluation en
  **brouillon** en SAÉ 1.01.
- **Marcelle Breton** (`99000103`) : une trace sans contextualisation, et AC12.01
  validé puis redescendu « en cours » : une **régression en attente**.

Les autres étudiants n'ont rien : **Sophie Lebon** (`99000104`, TD1) sert
au parcours en direct.

## 3. Scénario

### Acte 1 — Le cadre (directrice, 3 min)

Compte `demo.direction`.

1. **Référentiel** : les 5 compétences du GEII, les niveaux, les AC. Dire que
   le référentiel viendra d'Orébut, et qu'il s'agit ici de la pré-version du
   PN 2027.
2. **Étudiants** : la promotion de S1, importée d'un fichier (ScoDoc plus tard).
3. **Situations** : les deux SAÉ, avec leurs dates et les AC visés.

### Acte 2 — L'étudiante en direct (Sophie Lebon, 10 min)

Compte `99000104` (Sophie Lebon).

1. **Situations → SAÉ 1.02** : la section « Mon positionnement dans cette
   situation » ; se positionner « en cours d'acquisition » sur AC12.01.
2. **Déposer une trace** dans la SAÉ 1.02 : un titre, une phrase, une photo
   prise au téléphone ou n'importe quelle image.
3. Sur la trace : **contextualiser** (qui, quand, quoi, où), puis
   « Enregistrer la contextualisation ». Faire remarquer que le badge
   « à compléter » disparaît.
4. **Utiliser comme preuve** → « Vérifier » : cocher AC12.01, répondre aux
   trois questions « prouver », « Enregistrer la preuve ».
5. **Mon PAÉ → Vérifier** : la preuve apparaît sous AC12.01, avec le
   positionnement.

### Acte 3 — L'enseignante évalue (Nadia Benali, 10 min)

Compte `demo.sae102`.

1. **Situations → SAÉ 1.02** : la section « Évaluations » liste la promotion ;
   Franck est « publiée », Sophie « à évaluer ».
2. Ouvrir **Sophie Lebon** :
   - AC12.01 : « Acquis » ; le compteur réclame **1 axe** ;
   - cocher la preuve qu'elle vient de déposer ;
   - **Ajouter un axe** (ex. « Noter la sonde utilisée »), le rattacher à
     AC12.01 ;
   - un critère transversal, par exemple « Démarche », et l'aide « Acquis : … » ;
   - **Enregistrer le brouillon**, puis **Publier l'évaluation** et
     **Confirmer la publication** : une évaluation publiée est définitive.
3. Montrer un refus : sur un autre étudiant, mettre AC12.02 « En cours » sans
   axe, publier et confirmer : le message dit combien d'axes manquent.

### Acte 4 — Le retour (Sophie, puis Franck, 5 min)

1. Compte Sophie, **Mon PAÉ → Vérifier** : AC12.01 acquis, la SAÉ et la date
   de validation, l'axe à travailler ; l'écart entre son positionnement (« en
   cours ») et l'évaluation (« acquis »).
2. Compte Franck (`99000101`), **Mon PAÉ** : les deux compétences ouvertes en
   S1, les preuves complètes et incomplètes, l'écart sur AC12.02.

### Acte 5 — La régression (responsable de « Vérifier », 3 min)

Compte `demo.verifier` : le lien **Régressions** porte un compteur. La page montre
Marcelle Breton, AC12.01 passé d'« acquis » à « en cours », avec le commentaire de
l'évaluatrice. Choisir « Maintenir » ou « Annuler » (motif obligatoire : le niveau acquis
est alors rétabli dans son PAÉ), puis « Enregistrer la décision ».

Dans la page d'évaluation (acte 3), montrer aussi les **co-évaluateurs** : cocher un
collègue rend l'évaluation commune.

### Acte 6 — Le suivi (référente PAÉ, 2 min)

Compte `demo.referent` : **Étudiants → Sophie Lebon** : ses traces, son PAÉ,
l'évaluation publiée. Un étudiant du TD2 n'est pas visible par la référente.

### Acte 7 — Le portfolio entreprise (Nathan, 3 min, facultatif)

Compte de Nathan Lambert : **Portfolio entreprise → Candidature en alternance**.
Montrer la preuve reformulée sans code d'AC ni nom de SAÉ (puis, avec votre
propre compte, référent PAÉ de Nathan, la commenter), puis la section
**Savoir-être** : ajouter la courbe sous « Autonomie », la reformuler, cocher
son image. **Exporter** en PDF, puis **créer un lien de partage** et l'ouvrir
dans une fenêtre privée : le recruteur lit le portfolio sans compte. Depuis
une trace, la section « Savoir-être » montre l'étiquetage.

### Acte 8 — Le PAÉ final (Nathan, puis la directrice, 3 min, facultatif)

Compte de Nathan : **PAÉ final → PAÉ final du S3** (échéance quatre semaines
après le chargement de la démo, trame au choix). La partie « Vérifier » est
commencée : une preuve validée insérée, les critères « Résultat » et
« Démarche » rédigés. Basculer en **Vue jury** : les AC couverts par une
preuve, ceux qui ne le sont pas. Compte `demo.direction` : **PAÉ finaux**, le
tableau des remises (Nathan « En cours », les autres « Pas commencé »), puis
créer un jury, y ajouter un membre et lui affecter Nathan.

## 4. Points à faire remarquer

- Une trace est un matériau : elle ne devient preuve qu'avec une analyse.
- Une preuve peut réunir plusieurs traces, de plusieurs SAÉ : dans le PAÉ, on
  coche les traces sous les AC, puis on compose la preuve.
- L'étudiant soumet sa preuve ; un enseignant d'une SAÉ de ses traces la valide
  ou la renvoie avec un motif. Compte `demo.tp301` : lien **Preuves**, filtré
  sur son groupe TP3A ; chaque étape reste dans l'historique de la preuve.
- Pas de note : quatre niveaux par AC, des axes obligatoires selon le niveau
  (2-3 / 2 / 1 / 0), réglables par département.
- Une évaluation publiée est définitive ; une régression d'un AC déjà validé
  demande une confirmation et un commentaire, puis le responsable de la
  compétence la maintient ou l'annule.
- Chacun ne voit que son périmètre (SAÉ, compétence, groupe, département).
- Les savoir-être ne servent qu'au portfolio entreprise : ils n'apparaissent
  dans aucune évaluation.

## 5. Ce qui n'est pas encore là (et quand)

ScoDoc et CAS réel (février 2027), capture mobile hors ligne (mars-avril),
guides de réflexion (Gibbs, 5 Pourquoi…) et banque d'axes (avril-mai). Voir le plan technique,
`docs/specs/02-plan-technique.md`.

## 6. Remettre la base à zéro

La commande ne supprime rien. Pour repartir d'une base propre :

```bash
docker compose --env-file .env -f docker/compose.dev.yml down -v   # efface la base de développement
docker compose --env-file .env -f docker/compose.dev.yml up -d
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py demo_data --operateur <votre identifiant>
```

Les pièces jointes restent dans `var/protected/` : les effacer aussi si besoin.
