# Spécification produit — Jalonia (MVP)

> Brief produit Speckit, étape 2. Version de travail v2 du 2026-12-10, à valider.
> Choix validés : MVP « PAÉ et situations (SAÉ, stage, alternance, jeux, situations personnelles) »,
> une instance par IUT, CAS d'abord et Renater plus tard, intégrations avec
> Orébut, ScoDoc, Moodle, Apogée/Pégase et export.
> Arbitrages du 2026-12-10 : la validation des AC revient aux enseignants
> responsables ; échelle d'évaluation NACQ / en cours / acquis / dépassé avec
> des axes d'amélioration obligatoires ; licence MIT ; ScoDoc 9 en lecture
> seule ; entrée par situation et traces réutilisables ; PAÉ final évalué
> par un jury (5 critères, A/NA, note configurable, texte) ; téléphones
> autorisés pendant les jeux ; questionnaires dans Jalonia.
> Sources : PN 2027 GEII (pré-version non validée CCN), Cadre général § 3,
> p. 16-17, et fiches PAÉ 1.101 / 1.102. Supports « APC et PAÉ en BUT GEII »
> (dépôt pédagogique du département GEII de l'IUT Lyon 1).

## Contexte

Les IUT forment et évaluent par l'approche par compétences (APC). Le PN 2027
fait de la **démarche PAÉ (portfolio d'apprentissage et d'évaluation)** le
dispositif central d'évaluation des compétences :

- **Un PAÉ par compétence.** L'étudiant construit un PAÉ « Concevoir », un PAÉ
  « Vérifier », puis un pour chaque nouvelle compétence (Maintenir, compétence
  de parcours).
- **Deux faces.** La face *apprentissage* contient tout : traces brutes,
  réussites, échecs analysés, brouillons. Elle est lue par l'étudiant et ses
  encadrants. La face *évaluation* est une sélection de preuves commentées,
  présentée à un jury.
- **De la trace à la preuve.** Trace + analyse = preuve. L'analyse
  *contextualise* (qui, quand, quoi, où) puis *prouve* (pourquoi, comment), en
  citant les AC et les composantes essentielles.
- **Calendrier.**
  - S1 : acquisition de la démarche (PAÉ 1.101 Concevoir, PAÉ 1.102 Vérifier).
    Une première production porte sur au moins une compétence. L'étudiant se
    positionne **sans évaluation sommative**, et l'équipe évalue
    l'appropriation de la démarche.
  - À partir du S2 : les semestres impairs servent à suivre la montée en
    compétences (la démarche n'y est pas évaluée). Les semestres pairs servent
    à évaluer le niveau par une **démonstration**, selon cinq critères :
    *résultat, démarche, justification, retour critique, capacité
    d'adaptation*.
- **Le PAÉ n'est pas le portfolio de présentation.** Le PAÉ est destiné à
  l'équipe pédagogique. Le portfolio de présentation (ou passeport
  professionnel), travaillé en PPP, valorise les compétences auprès du monde
  socio-économique. Les deux ne doivent pas être confondus.
- **Accompagnement partagé** entre les enseignants de PPP, les enseignants qui
  forment à la démarche (SAÉ ou éléments « Démarche portfolio ») et les
  encadrants des SAÉ, avec un jury aux semestres pairs.

Le département GEII de l'IUT Lyon 1 accompagne cette démarche avec un
dispositif pédagogique complet :
- **Jeux sérieux de type escape game.**
  - BUT1 : « Verrouillé ! » et « La boîte noire », en fin de S1.
  - BUT2 : « Le recrutement », lecture critique de portfolios de candidats,
    en S4.
  - BUT3 : « L'audit », audit du PAÉ d'une étudiante fictive puis page de
    portfolio de présentation, en S5 ou S6.
- **Activités de suivi** : séance « Du jeu au PAÉ », fiches d'analyse de SAÉ,
  séminaires traces, grille co-construite, évaluation par les pairs puis
  autoévaluation, plan d'action après le jury.
- **Mesure du dispositif** : quiz avant, après et à J+30, régularité des
  dépôts de traces, qualité des preuves au premier oral, enquête de
  satisfaction.

**L'outil de PAÉ du département n'est pas encore choisi** (Moodle, Karuta,
Mahara ou dossier partagé). Jalonia vise à combler ce manque.

## Problème

1. **Aucun outil ne suit la démarche PAÉ du PN 2027.** Karuta et Mahara sont
   des outils de portfolio génériques. Ils ne connaissent ni le PAÉ par
   compétence, ni les deux faces, ni le calendrier impair/pair, ni les cinq
   critères de la démonstration.
2. **Le PAÉ est coupé des activités où naissent les traces** : SAÉ, jeux,
   séminaires, stages. L'étudiant ressaisit tout en fin de semestre, alors que
   le PN demande un processus continu (« le PAÉ rempli en juin »).
3. **Rien ne guide la transformation d'une trace en preuve.** L'analyse
   « qui, quand, quoi, où / pourquoi, comment » reste théorique.
4. **Aucune vue longitudinale.** Personne ne voit la progression par AC sur
   six semestres, ni l'écart entre le positionnement de l'étudiant et celui
   de l'équipe.
5. **Le dispositif ne se mesure pas.** La régularité des dépôts, les quiz
   avant/après et la qualité des preuves au premier oral se calculent à la
   main.
6. **Saisie en double.** Étudiants, groupes et référentiels existent déjà dans
   Orébut, ScoDoc et Apogée.
7. **PAÉ et portfolio de présentation se mélangent.** Le PN demande de les
   distinguer, et aucun outil ne fait le lien de l'un vers l'autre.

## Personas

### Persona 1 : Étudiant de BUT
- **Rôle** : BUT1, BUT2 ou BUT3, en formation initiale ou en alternance, dans
  un parcours (ESE, EGE ou ARI en GEII).
- **Besoins** : savoir ce qu'il doit démontrer, collecter ses traces au fil
  de l'eau (y compris pendant un jeu ou une séance), être guidé pour les
  analyser, se positionner, recevoir des retours et préparer sa démonstration
  de niveau.
- **Frustrations** : un outil rébarbatif, un lien flou avec les activités, et
  tout fait dans l'urgence en fin de semestre.

### Persona 2 : Encadrant de SAÉ
- **Rôle** : conçoit, anime et évalue une SAÉ.
- **Besoins** : déclarer la SAÉ (AC visés, livrables, équipes), accompagner la
  collecte et l'analyse des traces, expliciter les critères (composantes
  essentielles) et évaluer la montée en compétences.
- **Frustrations** : des grilles dans des tableurs, des rendus sur Moodle, et
  rien qui remonte dans le PAÉ.

### Persona 3 : Enseignant de la démarche PAÉ / référent PAÉ
- **Rôle** : forme à la démarche (PAÉ 1.101 / 1.102, séance « Du jeu au
  PAÉ », séminaires) et suit un groupe d'étudiants. Le département prévoit un
  référent PAÉ.
- **Besoins** : voir l'avancement de ses étudiants, relire et commenter les
  analyses, organiser l'évaluation par les pairs et évaluer l'appropriation
  de la démarche en S1.
- **Frustrations** : ouvrir les portfolios un par un et relancer à la main.

### Persona 4 : Animateur de jeu sérieux
- **Rôle** : enseignant, ou étudiant de BUT2/BUT3 ou redoublant jouant un
  « agent », qui anime une salle du jeu.
- **Besoins** : savoir quelles équipes sont dans sa salle, vérifier que les
  traces des stations sont déposées, et lancer le quiz et le débriefing.
- **Note** : pour un étudiant, l'analyse de son rôle d'animateur alimente son
  propre PAÉ.

### Persona 5 : Enseignant de PPP
- **Rôle** : explique le référentiel et accompagne le passage du PAÉ au
  portfolio de présentation.
- **Besoins** : aider l'étudiant à reformuler ses preuves pour un recruteur.

### Persona 6 : Membre de jury de démonstration
- **Rôle** : évalue le niveau de compétence en semestre pair à partir de la
  face évaluation du PAÉ (et de l'oral).
- **Besoins** : un dossier figé et lisible, la grille aux cinq critères, le
  positionnement de l'étudiant face à celui de l'équipe, et la saisie de la
  décision et du conseil.

### Persona 7 : Directeur des études / chef de département
- **Rôle** : organise la formation, les activités, les jurys et le dispositif
  PAÉ.
- **Besoins** : configurer le département, affecter référents et jurys, suivre
  l'avancement par promotion et mesurer l'effet du dispositif.

### Persona 8 : Administrateur de l'instance (DSI ou service numérique de l'IUT)
- **Besoins** : un déploiement simple, le CAS, les connecteurs, des
  sauvegardes et la conformité RGPD.

### Persona 9 (secondaire) : Recruteur, tuteur entreprise, maître d'apprentissage
- **Besoins** : consulter le *portfolio de présentation* (pas le PAÉ) par un
  lien de partage, sans compte.

## Parcours en trois temps

Jalonia suit le déroulé de la démarche PAÉ. Toutes les entrées se font **par
situation**, et les traces sont **réutilisables**.

```text
1. COLLECTER                2. CONSTRUIRE LE PAÉ            3. PAÉ FINAL
   (par situation)             (mise en œuvre, par compétence)  (évaluation)

 SAÉ 1.01 ──┐                ┌─ PAÉ Concevoir ─────────┐      ┌─ PAÉ final Concevoir N1 ─┐
 Jeu        ├─► bibliothèque │   preuve = trace        │      │ sélection figée          │
 Stage      │   de traces ───┤     + analyse « prouver » ├────► │ + synthèse               │──► évaluation
 Alternance │   (contexte    │   positionnement par AC │      │ + positionnements        │    (S1 : démarche ;
 Situation  ┘   qui/quand/   └─ PAÉ Vérifier ──────────┘      └──────────────────────────┘     pair : jury)
 personnelle    quoi/où)        (même trace réutilisable)
```

1. **Collecter.** Chaque situation est une porte d'entrée : SAÉ, stage,
   alternance, jeu sérieux, séance, projet, ou **situation personnelle**
   définie par l'étudiant (engagement associatif, job, projet perso,
   compétition…). L'étudiant y dépose ses traces au fil de l'eau et les
   *contextualise* une fois pour toutes (qui, quand, quoi, où ; ma part du
   travail). Les traces s'accumulent dans **sa bibliothèque**, classées par
   situation.
2. **Construire le PAÉ.** Pour chaque compétence, l'étudiant **puise dans sa
   bibliothèque**, quelle que soit la situation d'origine, et fait de ses
   traces des preuves en écrivant la partie *prouver* (pourquoi, comment ; AC
   et CE cités). Une même trace peut servir dans plusieurs PAÉ ou pour
   plusieurs AC, avec une analyse « prouver » propre à chaque usage. Il se
   positionne sur les AC. Les enseignants commentent, évaluent les AC et
   formulent des axes d'amélioration.
3. **PAÉ final.** À l'échéance (fin de S1, puis chaque semestre pair),
   l'étudiant compose la version d'évaluation : il sélectionne ses preuves,
   rédige une synthèse et fixe ses positionnements. Il la soumet, elle est
   figée, puis évaluée.

## Modèle métier (vocabulaire)

| Notion | Définition dans Jalonia |
|---|---|
| Référentiel | Version datée d'un PN pour une spécialité : compétences, niveaux, AC, composantes essentielles (CE), familles de situations professionnelles, parcours. Plusieurs versions coexistent (PN 2022 / 2027). |
| Situation | **Porte d'entrée de toute trace.** Types : SAÉ, stage, alternance, jeu sérieux, séance (PAÉ, séminaire, atelier), projet, **situation personnelle**. Une situation *institutionnelle* est créée par l'équipe pédagogique ; elle a un semestre, des AC visés et éventuellement des livrables, des sessions et des équipes. Une situation *personnelle* est créée par l'étudiant : titre, période, contexte, AC qu'il pense mobiliser. Un stage ou une alternance porte en plus l'entreprise, le tuteur, la mission et les dates. Toute situation peut être reliée à une famille de situations du référentiel. |
| Session | Occurrence datée d'une situation institutionnelle (une salle, un créneau), avec des groupes ou équipes, des animateurs et des étapes (stations d'un jeu). |
| Équipe | Groupe d'étudiants dans une situation. Une trace d'équipe est partagée avec chaque membre. |
| Trace | Tout ce qui reste d'une situation : photo, compte rendu, code, mesure, grille, courriel, retour d'un pair. Elle appartient à une situation et à la bibliothèque de l'étudiant, et porte la **contextualisation** (qui, quand, quoi, où ; ma part du travail). |
| Bibliothèque | Toutes les traces d'un étudiant, toutes situations confondues, filtrables par situation, date, type, AC et usage (déjà utilisée ou non dans un PAÉ). |
| Preuve | **L'usage d'une trace dans un PAÉ** : la trace, plus une analyse *prouver* (pourquoi, comment, AC et CE cités) propre à cet usage, rattachée à un ou plusieurs AC d'un niveau. Une trace peut donner plusieurs preuves. |
| PAÉ | Un par étudiant et par compétence, sur toute la formation. C'est l'espace de travail (face apprentissage) : preuves, positionnements, commentaires, évaluations d'AC, axes. |
| Positionnement | Autoévaluation de l'étudiant sur chaque AC : *non abordé / en cours d'acquisition / acquis* (configurable). Il est confronté à l'évaluation des enseignants. |
| Évaluation d'AC | Jugement d'un **enseignant responsable** (de la situation ou de la compétence) sur un AC, à partir des preuves : *NACQ / en cours d'acquisition / acquis / dépassé*. Elle valide l'AC ; il n'y a pas de calcul automatique. |
| Axe d'amélioration | Piste de progrès obligatoire selon le niveau : **NACQ 2 à 3, en cours 2, acquis 1, dépassé 0** (configurable). Il alimente le plan d'action. |
| PAÉ final | Version d'évaluation d'un PAÉ pour une compétence et un niveau : preuves sélectionnées, synthèse et positionnements, **figée à la soumission**. Première production en S1, démonstration de niveau en semestre pair. |
| Évaluation du PAÉ final | En S1 : appropriation de la démarche, sans décision de niveau. En semestre pair, le jury évalue **chacun des 5 critères** (résultat, démarche, justification, retour critique, capacité d'adaptation) sur l'échelle NACQ → dépassé, avec la même règle d'axes. Il rend une **décision A / NA**, une **note** (activable et paramétrable par département : barème, coefficient) et un **texte** (appréciation, conseil). |
| Guide de réflexion | Suite de **questions guides** associée à un moment du parcours (à chaud, contextualiser, prouver, analyse de pratique, synthèse du PAÉ final, plan d'action). Les réponses sont enregistrées **question par question**. Les guides sont paramétrables par département et par situation, et leur étayage diminue au fil des semestres. |
| Portfolio de présentation | Document PPP destiné au monde professionnel, construit à partir de preuves reformulées. Il est distinct du PAÉ. |

## User Stories

Priorités MoSCoW à l'échelle du MVP.

### A. Référentiel et organisation

| # | En tant que… | Je veux… | Afin de… | Priorité |
|---|---|---|---|---|
| A1 | administrateur | importer un référentiel BUT depuis l'export Orébut | rester conforme au PN sans ressaisie | MUST |
| A2 | administrateur | gérer plusieurs versions de référentiel (PN 2022, PN 2027) et compléter une version incomplète (ex. CE de 2022 tant que celles de 2027 manquent) | suivre la transition entre PN | MUST |
| A3 | directeur des études | configurer le département : spécialité, parcours, semestres, éléments PAÉ (1.101, 1.102…), échéances des PAÉ finaux, échelles, règle d'axes, note du jury | adapter la démarche à l'IUT | MUST |
| A4 | tout utilisateur | consulter le référentiel (compétences, niveaux, AC, CE, familles de situations) | savoir ce qui est attendu | MUST |
| A5 | administrateur | gérer plusieurs départements dans une instance | servir tout l'IUT | MUST |

### B. Utilisateurs, rôles et authentification

| # | En tant que… | Je veux… | Afin de… | Priorité |
|---|---|---|---|---|
| B1 | utilisateur | me connecter avec le CAS de mon université | ne pas avoir de nouveau mot de passe | MUST |
| B2 | administrateur | synchroniser étudiants, semestres, parcours et groupes depuis ScoDoc 9 | éviter la saisie | MUST |
| B3 | administrateur | importer étudiants et groupes par fichier CSV | avoir une solution de secours sans connecteur | MUST |
| B4 | directeur des études | attribuer des rôles limités à un périmètre : responsable de situation (SAÉ, jeu, stage), responsable de compétence, référent PAÉ, enseignant de PPP, tuteur de stage, animateur (y compris étudiant), membre de jury | refléter l'accompagnement partagé prévu par le PN | MUST |
| B5 | administrateur | importer les inscriptions depuis Apogée ou Pégase | couvrir les IUT sans ScoDoc | SHOULD |
| B6 | administrateur | brancher plus tard une connexion SAML (Renater) | ouvrir l'outil à d'autres établissements | COULD (prévu dans l'architecture) |

### C. Temps 1 : situations et collecte des traces

| # | En tant que… | Je veux… | Afin de… | Priorité |
|---|---|---|---|---|
| C1 | directeur des études | créer les situations institutionnelles d'un semestre (SAÉ, jeu sérieux, séance PAÉ, séminaire…) et rattacher les AC visés | relier chaque situation au référentiel | MUST |
| C2 | étudiant | déclarer mon stage ou mon alternance comme une situation (entreprise, tuteur, mission, dates), ou la recevoir pré-remplie si l'équipe l'a créée | y collecter mes traces de terrain | MUST |
| C3 | étudiant | créer une **situation personnelle** (titre, période, contexte, AC que je pense mobiliser) | valoriser toutes mes expériences, y compris hors formation | MUST |
| C4 | étudiant | déposer une trace dans une situation et la contextualiser (qui, quand, quoi, où ; ma part du travail) | constituer ma matière première | MUST |
| C5 | étudiant | déposer une trace depuis mon téléphone en quelques secondes pendant une séance ou un jeu (photo, avec la station), quitte à la contextualiser plus tard | appliquer « pas de trace, pas de sortie » | MUST |
| C6 | étudiant | voir arriver dans ma bibliothèque les traces d'équipe, les rendus et les évaluations de mes situations institutionnelles | ne rien ressaisir | MUST |
| C7 | encadrant | définir des livrables (description, échéance, individuel ou équipe) dans une situation | organiser les rendus | MUST |
| C8 | encadrant | créer des sessions (date, salle, groupes, animateurs) et des équipes, à la main ou automatiquement | organiser un jeu ou une SAÉ pour toute la promotion (4 salles en parallèle) | MUST |
| C9 | animateur | voir en temps réel quelles équipes de ma salle ont déposé leurs traces par station | vérifier la condition de sortie | SHOULD |
| C10 | encadrant | associer un guide de réflexion à une situation (ex. fiche « Analyse personnelle de SAÉ », « carnet de mission ») | guider la réflexion juste après la situation | SHOULD |
| C11 | encadrant | dupliquer une situation (jeu, SAÉ) d'une année sur l'autre | réutiliser le dispositif | SHOULD |
| C12 | référent PAÉ | voir les situations personnelles de mes étudiants et les commenter | accompagner leur valorisation | SHOULD |
| C13 | étudiant | rédiger une seule **fiche entreprise** pour mon stage ou mon alternance (activité, organisation, service, mission), à laquelle chaque trace du stage se réfère | ne pas répéter le contexte dans chaque trace | SHOULD |

### D. Temps 2 : construire le PAÉ

| # | En tant que… | Je veux… | Afin de… | Priorité |
|---|---|---|---|---|
| D1 | étudiant | disposer d'un PAÉ par compétence de mon parcours, ouvert au fil des semestres | appliquer le PN | MUST |
| D2 | étudiant | parcourir ma bibliothèque de traces (filtres : situation, date, AC, déjà utilisée ou non) et en ajouter une à un PAÉ | réutiliser mes traces sans les redéposer | MUST |
| D3 | étudiant | transformer une trace en preuve en rédigeant la partie « prouver » (pourquoi, comment, AC et CE cités) | passer de la trace à la preuve | MUST |
| D4 | étudiant | réutiliser une même trace dans plusieurs PAÉ ou pour plusieurs AC, avec une analyse propre à chaque usage | exploiter une situation riche sur plusieurs compétences | MUST |
| D5 | étudiant | me positionner sur chaque AC et voir l'écart avec l'évaluation des enseignants | engager le dialogue | MUST |
| D6 | enseignant responsable | évaluer un AC (NACQ / en cours / acquis / dépassé) avec les axes requis par le niveau et un commentaire facultatif | valider les AC et donner un retour actionnable | MUST |
| D7 | encadrant / référent | commenter une trace ou une preuve et demander une reprise | accompagner la réflexivité | MUST |
| D8 | étudiant | voir ma progression par compétence, niveau et AC sur les 3 ans | savoir où j'en suis | MUST |
| D9 | étudiant | voir mes axes d'amélioration ouverts par compétence | savoir sur quoi travailler | MUST |
| D10 | étudiant | rédiger un plan d'action à partir des axes et du texte du jury, puis indiquer pour chaque axe s'il est traité, avec une preuve à l'appui | progresser au semestre suivant | SHOULD |
| D11 | enseignant responsable | évaluer par lot, sous forme de grille étudiants × AC, en réutilisant des axes déjà rédigés | tenir le rythme sur une promotion | SHOULD |
| D12 | évaluateur de SAÉ | ouvrir, pendant l'oral d'une SAÉ, le PAÉ de l'étudiant **filtré sur les preuves issues de cette SAÉ**, et y évaluer les AC | appuyer l'évaluation orale de la SAÉ sur la démarche réflexive | SHOULD |

### E. Temps 3 : PAÉ final et évaluation

| # | En tant que… | Je veux… | Afin de… | Priorité |
|---|---|---|---|---|
| E1 | étudiant | composer le PAÉ final d'une compétence en sélectionnant mes preuves, en les ordonnant (modèle « page de PAÉ ») et en rédigeant une synthèse | préparer ma démonstration | MUST |
| E2 | étudiant | soumettre le PAÉ final, qui est alors figé (et figé d'office à l'échéance) | que l'évaluation porte sur une version stable | MUST |
| E3 | référent PAÉ | évaluer en S1 l'appropriation de la démarche, sans décision de niveau | appliquer PAÉ 1.101 / 1.102 | MUST |
| E4 | membre de jury | évaluer en semestre pair chacun des 5 critères sur l'échelle NACQ → dépassé avec les axes requis, puis rendre une décision A / NA, une note (si activée) et un texte | évaluer selon le PN et le règlement local | MUST |
| E5 | référent PAÉ | organiser une évaluation par les pairs sur une grille (éventuellement co-construite) | développer le regard critique (dispositif de Nîmes) | SHOULD |
| E6 | directeur des études | configurer les grilles et la note du jury (activée ou non, barème, coefficient) | appliquer les modalités locales | MUST |
| E7 | directeur des études | constituer les jurys et leur affecter les PAÉ finaux | organiser la session | MUST |

### R. Réflexivité et analyse de pratique

Les questions guides structurent l'écriture réflexive à chaque moment du
parcours. Le jeu de questions ci-dessous est livré par défaut ; chaque
département peut le modifier.

| Moment | Quand | Questions guides par défaut |
|---|---|---|
| **1. À chaud** (journal de bord, 2 à 5 min, sur téléphone) | Fin de séance, de session de jeu ou de semaine de stage | Qu'ai-je fait concrètement ? Qu'est-ce qui a fonctionné, qu'est-ce qui a bloqué ? Qu'ai-je appris ou compris ? Quelle trace je garde ? |
| **2. Contextualiser** (sur la trace) | Au dépôt ou plus tard | Qui : seul ou en équipe, et quelle était ma part ? Quand ? Quoi : tâche, livrable, contraintes ? Où : quelle situation, quel cadre ? |
| **3. Prouver** (sur la preuve, pour chaque AC) | En construisant le PAÉ | Quel AC cette trace démontre-t-elle, à quel niveau ? Pourquoi ce que j'ai fait est-il de qualité : critère, mesure, composante essentielle respectée ? Comment m'y suis-je pris : quels choix, quelles options écartées ? Qu'est-ce qui montre que c'est moi qui sais le faire ? |
| **4. Analyse de pratique** (méthode au choix, Gibbs par défaut) | Après une situation marquante, en particulier un échec, un écart ou un imprévu | Selon la méthode choisie dans la bibliothèque ci-dessous. Gibbs : description, ressenti, évaluation, analyse, conclusion, plan d'action. 5 Pourquoi : problème, puis « Pourquoi ? » répété jusqu'à la cause racine, puis action corrective et vérification. |
| **5. Synthèse du PAÉ final** (selon les 5 critères du PN) | Avant de soumettre le PAÉ final | Résultat : qu'ai-je produit, et en quoi cela répond-il à l'attendu ? Démarche : comment ai-je procédé ? Justification : pourquoi ces choix ? Retour critique : quelles limites, quelles améliorations ? Capacité d'adaptation : face à un imprévu ou dans une autre situation, qu'ai-je adapté, que ferais-je ? |
| **6. Plan d'action** (pour chaque axe d'amélioration) | Après une évaluation ou un jury | Que vais-je faire ? Dans quelle situation ? Comment saurai-je que c'est acquis ? |

**Bibliothèque de méthodes d'analyse.** Elles sont décrites en détail dans
`docs/guide/methodes-analyse-reflexive.md`.

| Méthode | Usage | Priorité |
|---|---|---|
| Cycle de Gibbs (adapté) | Analyse de pratique individuelle, méthode par défaut | MUST |
| **5 Pourquoi** (cause racine) | Remonter à l'origine d'un échec ou d'un écart, seul ou en équipe ; action corrective et préventive | MUST |
| Ishikawa (5M) | Recenser et classer les causes avant les 5 Pourquoi | SHOULD |
| QQOQCCP | Décrire complètement une situation ou un problème | SHOULD |
| Retour d'expérience (RETEX) | Bilan prévu / réalisé / écarts en fin de SAÉ, de projet ou de stage | SHOULD |
| GEASE | Séance collective pour **comprendre** une situation vécue (6 phases, conseils interdits) | SHOULD |
| CODEV (codéveloppement) | Séance collective pour **agir** sur un problème ou un projet actuel (le client repart avec un plan d'action) | SHOULD |
| Incident critique (Flanagan) | Analyser un moment décisif | COULD |
| ALACT (Korthagen) | Construire et tester une autre façon d'agir | COULD |
| Méthodes créées par le département | Avec le moteur de guides (types de questions : texte, étape répétable, choix, tableau, lien vers une trace) | MUST (le moteur) |

| # | En tant que… | Je veux… | Afin de… | Priorité |
|---|---|---|---|---|
| R1 | étudiant | être guidé par des questions à chaque moment (contextualiser, prouver, synthèse), avec une zone de réponse par question | savoir quoi écrire et apprendre la démarche | MUST |
| R2 | étudiant | rédiger une analyse de pratique guidée sur une situation (cycle en 6 temps) et la garder comme trace réflexive dans ma bibliothèque | prendre du recul sur mes réussites et mes échecs (critère « retour critique ») | MUST |
| R3 | étudiant | remplir un journal de bord à chaud en quelques minutes sur téléphone, éventuellement à la demande de l'encadrant à la fin d'une séance | garder la mémoire de ce que j'ai fait | SHOULD |
| R4 | directeur des études | modifier les guides (questions, ordre, obligatoire ou facultatif) par département, et en associer un à un type de situation ou à une situation donnée | adapter les questions à la spécialité et aux pratiques de l'équipe | MUST |
| R5 | directeur des études | régler un **étayage dégressif** : toutes les questions en S1, puis moins de questions obligatoires, et une réponse libre autorisée à partir du S3 | accompagner vers l'autonomie réflexive | SHOULD |
| R6 | animateur formé | organiser une **séance collective** GEASE ou CODEV : situation de type « analyse de pratique », rôles (animateur, narrateur ou client, observateur, participants ou consultants), mode animateur projetable (phases, minuteur indicatif, règles et consignes). Pour le CODEV, le plan d'action du client est suivi à la séance suivante. | pratiquer l'analyse de pratique en groupe dans un cadre strict | SHOULD |
| R8 | étudiant ou équipe | mener une analyse « 5 Pourquoi » sur un problème (chaîne de 1 à 7 « Pourquoi ? », marquage de la cause racine, action corrective, action préventive, moyen de vérification), éventuellement à partir d'un Ishikawa | remonter à la cause racine plutôt qu'au symptôme | MUST |
| R9 | directeur des études | choisir les méthodes proposées par le département, modifier leurs questions ou en créer de nouvelles | adapter la bibliothèque aux pratiques de l'équipe | MUST |
| R7 | encadrant / référent | lire les réponses aux questions guides et commenter une question précise | cibler mon retour | SHOULD |

### F. Suivi et mesure du dispositif

| # | En tant que… | Je veux… | Afin de… | Priorité |
|---|---|---|---|---|
| F1 | référent PAÉ | un tableau de bord de mes étudiants : traces à relire, régularité des dépôts, avancement par compétence | prioriser le suivi | MUST |
| F2 | directeur des études | voir l'avancement par promotion (PAÉ finaux soumis, évaluations faites, décisions A / NA) | préparer les jurys | SHOULD |
| F3 | concepteur du dispositif | indicateurs de régularité des dépôts dans le temps (par semaine, avant et après un jeu) | mesurer l'effet des jeux | SHOULD |
| F4 | concepteur du dispositif | créer dans Jalonia des questionnaires rattachés à une situation (quiz avant / après / J+30, satisfaction), avec import d'une banque de questions au format GIFT et envoi programmé du J+30 | évaluer le dispositif sans changer d'outil | SHOULD |
| F5 | concepteur du dispositif | exporter des données anonymisées (régularité, quiz, résultats) | analyser ou publier (ex. dossier GESI) | COULD |
| F6 | utilisateur | recevoir des notifications : commentaire, reprise demandée, échéance, PAÉ final à évaluer, questionnaire à remplir | ne rien manquer | SHOULD |

### G. Mise en forme du portfolio (modèles de sortie), présentation et export

**Principe : le contenu est séparé de la mise en forme.** Les preuves,
analyses, synthèses et positionnements sont saisis une seule fois. Un
**modèle de sortie** les met en forme. L'étudiant peut changer de modèle sans
rien perdre. Le jury dispose toujours, en plus, d'une **vue normalisée**
(toutes les preuves, AC par AC), quel que soit le modèle choisi.

| Modèle de sortie | Description | Priorité |
|---|---|---|
| **Document guidé** | Trame imposée par le département : « page de PAÉ » (compétence, AC, preuves), synthèse selon les 5 critères. Modèle par défaut. | MUST |
| **Document libre** | Page composée librement par blocs : titres, texte, images, **preuves insérées**, citations. | MUST |
| **Trame temporelle** | Frise : les preuves placées dans le temps par situation et par semestre, avec l'évolution des positionnements et des évaluations. Elle montre la progression. | SHOULD |
| **Carte mentale** | Compétence → niveaux → AC → preuves, générée automatiquement puis réorganisable et annotable par l'étudiant. | SHOULD |
| **Matrice AC × preuves** | Tableau croisé qui montre la couverture des AC par les preuves. | SHOULD |
| **Support de soutenance** | Diaporama généré (une diapositive par preuve ou par AC), à compléter pour l'oral. | COULD |
| **Modèles du département** | Création de nouveaux modèles par composition des précédents (ex. guidé + frise). | COULD |

| # | En tant que… | Je veux… | Afin de… | Priorité |
|---|---|---|---|---|
| G1 | étudiant / jury | exporter un PAÉ final en PDF dans son modèle, avec son évaluation une fois publiée | le fournir au jury ou l'archiver | MUST |
| G2 | étudiant | créer un portfolio de présentation, distinct du PAÉ, en partant de preuves que je reformule pour un recruteur | appliquer la distinction PAÉ / PPP | SHOULD |
| G3 | étudiant | partager le portfolio de présentation par un lien en lecture seule (révocable, avec expiration) ou en PDF | candidater en stage, alternance ou poursuite d'études | SHOULD |
| G4 | étudiant | exporter toutes mes données en archive ouverte (JSON et fichiers) | portabilité RGPD | MUST |
| G5 | étudiant | choisir le modèle de sortie de mon PAÉ final parmi ceux autorisés, et en changer sans perdre de contenu | présenter ma progression de la façon qui me convient | MUST |
| G6 | directeur des études | imposer un modèle ou autoriser une liste de modèles par échéance (ex. document guidé en S1, choix libre ensuite) | concilier cadrage et liberté | MUST |
| G7 | membre de jury | consulter le PAÉ final dans le modèle choisi **et** dans la vue normalisée, et ouvrir chaque preuve (trace, contextualisation, analyse) | évaluer sur les preuves, quelle que soit la forme | MUST |
| G8 | étudiant | utiliser les mêmes modèles pour le portfolio de présentation, plus un modèle « profil de compétences » (page web, CV de compétences) | valoriser mon parcours | SHOULD |
| G9 | étudiant | étiqueter mes traces avec des **savoir-être** (soft skills) d'une grille complémentaire définie par le département (ex. module d'intégration à l'université), utilisable seulement dans le portfolio de présentation | valoriser les soft skills sans les mêler à l'évaluation des AC | COULD |

### H. Ressources pédagogiques

| # | En tant que… | Je veux… | Afin de… | Priorité |
|---|---|---|---|---|
| H1 | concepteur de jeu | créer des PAÉ fictifs, en lecture seule, ouverts à une session (ex. les trois candidats du « Recrutement », le PAÉ de Nadia dans « L'audit ») | utiliser l'outil réel comme support de jeu | COULD |
| H2 | référent PAÉ | publier des exemples de preuves commentées (bonne et faible analyse) | montrer ce qu'est une preuve | COULD |

### I. Intégrations

| # | En tant que… | Je veux… | Afin de… | Priorité |
|---|---|---|---|---|
| I1 | administrateur | configurer le connecteur ScoDoc 9 (URL, compte d'API en lecture seule) et planifier la synchronisation | B2 | MUST |
| I2 | encadrant | ouvrir Jalonia depuis un cours Moodle (LTI 1.3) avec connexion directe | intégrer Jalonia à l'environnement de cours | SHOULD |
| I3 | directeur des études | exporter les décisions (A / NA, note, texte) par compétence en CSV ou PDF | éclairer les jurys de semestre ScoDoc sans écrire dans ScoDoc | COULD |
| I4 | administrateur | se connecter à Pégase par API | préparer la fin d'Apogée | COULD |

## Critères d'acceptation (stories MUST)

### A1 / A2 — Référentiels
- [ ] Given un export Orébut, When l'administrateur l'importe, Then
      compétences, niveaux, AC (codes compris, ex. `AC11.01`), CE, familles de
      situations et parcours sont créés à l'identique, avec la version du PN.
- [ ] Un fichier invalide est refusé avec un message clair, sans import
      partiel. Un import en double est détecté.
- [ ] Une version de référentiel peut emprunter des éléments manquants à une
      autre version, et cet emprunt est signalé visiblement.
- [ ] Une promotion est rattachée à une version de référentiel. Changer de
      version ne supprime aucune trace.

### B1 / B4 — Accès et rôles
- [ ] Un utilisateur CAS inconnu de l'instance n'obtient aucun accès aux
      données.
- [ ] Les rôles sont limités à un périmètre (situation, groupe, compétence,
      jury) : un responsable de SAÉ ne voit que les traces déposées dans sa
      SAÉ et les preuves qui en sont issues.
- [ ] Un étudiant animateur ne voit que l'état des dépôts (déposé ou non) des
      équipes de sa salle, jamais leur contenu.
- [ ] L'authentification passe par un backend configurable (CAS d'abord, SAML
      ensuite).

### B2 — Synchronisation ScoDoc 9
- [ ] La synchronisation, à la demande ou planifiée, crée ou met à jour sans
      doublon et produit un rapport : créés, modifiés, ignorés, erreurs.
- [ ] Un étudiant désinscrit est archivé, pas supprimé.
- [ ] Le connecteur est en **lecture seule** : aucune requête d'écriture vers
      ScoDoc, et un compte d'API avec les seuls droits de lecture suffit.
- [ ] Données lues : étudiants (identité, code NIP, identifiant CAS si
      disponible), formsemestres, inscriptions, parcours, partitions et
      groupes. Lecture du référentiel depuis ScoDoc : à évaluer, comme
      alternative à l'export Orébut.

### C1–C8 — Situations et collecte
- [ ] Toute trace appartient à exactement une situation. Il n'existe pas de
      trace « orpheline » ; une situation personnelle « Divers » par défaut
      peut servir de solution de repli.
- [ ] L'étudiant peut créer autant de situations personnelles qu'il le
      souhaite, les modifier et les supprimer tant qu'aucune de leurs traces
      n'est utilisée dans un PAÉ final soumis.
- [ ] Une situation de stage ou d'alternance porte : entreprise, tuteur
      (nom, contact), mission, dates. Le tuteur universitaire y a accès.
- [ ] Un jeu sérieux se déclare comme une situation de type « jeu », avec des
      sessions (salles), des équipes, des stations et des animateurs. Les AC
      visés sont facultatifs.
- [ ] Les équipes peuvent être générées automatiquement à partir des groupes
      de TD, par exemple 4 salles × 5 équipes.
- [ ] Sur téléphone, déposer une photo de station prend au plus 3 actions
      après la connexion. La contextualisation peut être complétée plus tard,
      et la trace reste marquée « à contextualiser » tant qu'elle ne l'est
      pas.
- [ ] Une trace d'équipe apparaît dans la bibliothèque de chaque membre. La
      contextualisation (« ma part du travail ») reste individuelle.
- [ ] Un rendu après l'échéance est accepté et marqué « en retard ».

### D1–D9 — Construire le PAÉ
- [ ] Chaque étudiant a un PAÉ par compétence de son parcours, et seulement
      pour les compétences ouvertes à son semestre.
- [ ] Ajouter une trace à un PAÉ crée une preuve **par référence** : la trace
      n'est pas dupliquée. Le fichier est stocké une seule fois, et la
      contextualisation est partagée entre ses usages.
- [ ] Une même trace peut donner plusieurs preuves (PAÉ ou AC différents),
      chacune avec sa propre analyse « prouver ». La bibliothèque indique où
      chaque trace est utilisée.
- [ ] Une preuve est complète quand la trace est contextualisée, que
      l'analyse « prouver » est rédigée et qu'au moins un AC est rattaché.
      Sinon, elle est marquée incomplète.
- [ ] Le positionnement par AC est historisé, et l'écart avec l'évaluation
      des enseignants est affiché.
- [ ] Évaluation d'AC : seul un enseignant responsable de la situation ou de
      la compétence peut évaluer. L'enregistrement est refusé si le nombre
      d'axes ne correspond pas au niveau (NACQ 2 à 3, en cours 2, acquis 1,
      dépassé 0). L'AC est validé à « acquis » ou « dépassé », le dernier état
      fait foi, et l'historique est conservé.
- [ ] Les données d'un étudiant ne sont visibles que de lui, de ses référents,
      des responsables des situations concernées (pour ces situations
      seulement), des jurys qui lui sont affectés (pour le PAÉ final seulement)
      et du directeur des études.
- [ ] Toute action (dépôt, commentaire, reprise, positionnement, évaluation)
      est horodatée et attribuée à son auteur.

### E1–E7 — PAÉ final et évaluation
- [ ] Un PAÉ final porte sur une compétence et un niveau. Il contient des
      preuves sélectionnées et ordonnées, une synthèse et les positionnements
      de l'étudiant.
- [ ] À la soumission, ou d'office à l'échéance, le PAÉ final est figé : un
      instantané immuable (textes et fichiers) est conservé, même si les
      traces ou les preuves sont modifiées ensuite.
- [ ] En S1, l'évaluation porte sur l'appropriation de la démarche, et aucune
      décision de niveau n'est possible.
- [ ] En semestre pair, chaque critère (résultat, démarche, justification,
      retour critique, capacité d'adaptation) est évalué NACQ, en cours,
      acquis ou dépassé, avec la règle d'axes. Le jury rend une décision
      **A / NA** et un **texte**, ainsi qu'une **note** si le département l'a
      activée (barème et coefficient paramétrables). Si le département a
      configuré une note minimale, une note incohérente avec la décision
      déclenche un avertissement.
- [ ] L'évaluation n'est visible de l'étudiant qu'une fois publiée par le
      jury. Il retrouve alors les axes dans son PAÉ et peut rédiger son plan
      d'action.
- [ ] En semestre impair, aucun PAÉ final de niveau n'est imposé
      (conformément au PN), mais le suivi de la montée en compétences reste
      disponible.

### R1 / R2 / R4 / R8 / R9 — Questions guides et méthodes d'analyse
- [ ] Chaque guide est une liste ordonnée de questions, chacune obligatoire ou
      facultative, avec une aide facultative (exemple de bonne réponse).
- [ ] Les réponses sont enregistrées question par question. L'export et la
      vue enseignant conservent cette structure.
- [ ] Une preuve est complète quand les questions obligatoires des guides
      « contextualiser » et « prouver » ont une réponse.
- [ ] Une analyse de pratique est une trace de type « réflexive » rattachée à
      une situation. Elle est réutilisable comme preuve, notamment pour le
      critère « retour critique ».
- [ ] Modifier un guide ne modifie pas les réponses déjà données : le guide
      est versionné, et chaque réponse garde le texte de sa question.
- [ ] Les guides par défaut (6 moments) et les méthodes Gibbs et 5 Pourquoi sont livrés à l'installation.
- [ ] **5 Pourquoi** : la chaîne compte de 1 à 7 niveaux, et chaque réponse
      est saisie séparément. L'analyse n'est complète qu'avec une cause racine
      marquée, une action corrective et un moyen de vérification. En équipe,
      la chaîne est partagée et la conclusion reste individuelle.
- [ ] **GEASE et CODEV** (même moteur de séance collective) : Jalonia n'enregistre ni l'exposé, ni les questions, ni les
      hypothèses (confidentialité). Après la séance, il crée seulement des
      traces individuelles **privées** : « ce que les hypothèses m'ont
      apporté » pour le narrateur, « ce que je retiens et ce que je vais
      mettre en place » pour chaque participant ; en CODEV, le plan d'action du
      client et « ce que j'ai appris » pour chacun. Seul l'étudiant les voit,
      jusqu'à ce qu'il les utilise comme preuve. La participation et le rôle
      sont enregistrés mais jamais évalués.

### F1 — Tableau de bord du référent
- [ ] Le tableau de bord affiche, par étudiant : traces à relire, traces à
      contextualiser, date du dernier dépôt, nombre de dépôts sur 4 semaines,
      preuves par compétence.
- [ ] Il s'affiche en moins de 2 s pour 40 étudiants.

### G5–G7 — Modèles de sortie
- [ ] Le contenu (preuves, analyses, synthèse) est indépendant du modèle :
      changer de modèle conserve tout le contenu. Les réglages propres à un
      modèle (positions sur la carte mentale, ordre des blocs) sont
      conservés par modèle.
- [ ] Dans le document libre, toute preuve insérée reste liée à sa trace :
      le jury peut l'ouvrir. Un PAÉ final dont le document libre ne contient
      aucune preuve est refusé à la soumission.
- [ ] L'instantané du PAÉ final enregistre le modèle et sa mise en page. Le
      rendu reste identique après la soumission, même si le modèle évolue
      ensuite (modèles versionnés).
- [ ] Tous les modèles s'exportent en PDF avec le même rendu qu'à l'écran.
      La vue normalisée est toujours incluse en annexe du PDF destiné au
      jury.
- [ ] Les modèles graphiques (carte mentale, frise) ont une alternative
      textuelle accessible (RGAA) : liste structurée équivalente.

### G1 / G4 — Export
- [ ] Le PDF d'un PAÉ final reprend l'identité de l'étudiant, la compétence,
      le niveau, les preuves (trace, contextualisation, analyse), les
      positionnements, la synthèse et, une fois publiée, l'évaluation.
- [ ] L'archive ouverte contient un JSON documenté (situations, traces,
      preuves, PAÉ, évaluations) et tous les fichiers, et peut être relue sans
      Jalonia.

## Hors scope (MVP)

- **Moteur de jeu numérique** : Jalonia n'exécute pas l'escape game. Codes,
  cadenas et énigmes restent physiques ; l'« escape numérique » H5P reste
  dans Moodle. Jalonia organise les sessions, collecte les traces et fait le
  lien avec le PAÉ.
- **SaaS hébergé multi-établissements** : une instance par IUT.
- **Fédération Renater (SAML)** : prévue, livrée après le MVP.
- **Module IA** (aide à l'analyse, suggestion d'AC) : plus tard, sous réserve
  du cadre éthique et RGPD.
- **Calcul des notes et validation des UE** : reste dans ScoDoc.
- **Application mobile native** : un site web responsive suffit, la saisie
  mobile étant soignée (C4).
- **Comptes pour les acteurs externes** : partage par lien uniquement.
- **Licence professionnelle** : pas de PAÉ au sens du BUT. Le modèle
  « situation / trace / preuve » pourra servir ensuite (blocs de compétences).
- **Migration depuis Karuta** : à étudier après le pilote.

## Contraintes

### Techniques
- Stack : Django + DRF, React 19 + TypeScript + Vite, MariaDB, Gunicorn et
  Nginx, déploiement par script.
- Une instance par IUT, facile à installer ; une image Docker est à envisager
  pour les DSI. Plusieurs départements par instance.
- **Saisie mobile de premier ordre** pour la collecte en séance : 4 salles en
  parallèle, une centaine d'étudiants qui déposent des photos en même temps.
  Le réseau peut être mauvais en salle : prévoir la reprise du dépôt.
- Authentification par backend interchangeable : CAS via django-cas-ng
  d'abord (sans `CASMiddleware`), SAML ensuite.
- Connecteurs isolés derrière une interface commune (ScoDoc, Apogée/Pégase,
  CSV).
- Stockage des fichiers local ou compatible S3, avec quotas et réduction des
  photos.
- Accessibilité **RGAA**, cible niveau AA.

### Business et calendrier
- Pilote : GEII de l'IUT Lyon 1, puis les autres départements de l'IUT, puis
  d'autres IUT (réseau GESI et autres départements GEII, comme Mulhouse).
- Jalon naturel : la **rentrée 2027**, avec le PN 2027 en BUT1. La première
  édition de « Verrouillé ! » avec Jalonia serait alors en fin de S1
  2027-2028. L'édition de janvier 2027 se fera sans l'outil. À confirmer.
- Positionnement : le premier outil conçu pour la démarche PAÉ du PN 2027,
  plus simple que Karuta et Mahara, relié à ScoDoc et Moodle.
- **Licence MIT** (open source). Elle facilite l'adoption par d'autres IUT et
  les contributions, et elle est compatible avec des dépendances sous
  licences permissives. Vérifier la compatibilité de chaque dépendance (pas
  de GPL dans le code distribué sans analyse préalable).
- Nom : la marque est à vérifier, voir la décision APMP du 2026-12-10.

### Légales
- **RGPD** : responsable de traitement = l'université qui héberge l'instance.
  Il faut une fiche registre, une information des étudiants, des durées de
  conservation, le droit d'accès et la portabilité (G4), et la minimisation.
- Photos prises en séance : d'autres étudiants peuvent y figurer (droit à
  l'image). Il faut une consigne et une option de floutage ou de retrait.
- Exploitation des données pour évaluer le dispositif (F3–F5) : anonymisation
  et information préalable, et avis du DPO si une publication est prévue.
- Données hébergées dans l'établissement : aucun envoi hors UE.
- Les traces restent la propriété de l'étudiant. Le partage externe ne
  concerne que le portfolio de présentation, et il est explicite.

## Apports d'autres IUT

Le schéma « Articulation des ressources et démarche APC en GEII » de l'IUT de
Mulhouse (2026) a conduit à ajouter, le 2026-12-10 : la fiche entreprise du
stage (C13), le PAÉ filtré par SAÉ pour l'oral (D12), la grille de savoir-être
pour le portfolio de présentation (G9) et l'évaluation conjointe avec le
tuteur entreprise (question 13, après le pilote).

## Questions ouvertes

| # | Question | Statut | Réponse |
|---|---|---|---|
| 1 | Que recouvre « PAÉ » ? | RESOLVED | Portfolio d'apprentissage et d'évaluation (PN 2027, § 3) : un par compétence, deux temps (S1 démarche, puis impair = montée, pair = démonstration). |
| 2 | Qui valide un AC ? | RESOLVED | Les enseignants responsables (de la situation ou de la compétence). Pas de calcul automatique. |
| 3 | Quelles échelles ? | RESOLVED | Enseignant : NACQ / en cours / acquis / dépassé, avec 2-3 / 2 / 1 / 0 axes. Étudiant : non abordé / en cours / acquis. Configurables. |
| 4 | Licence ? | RESOLVED | MIT. |
| 5 | Intégration ScoDoc ? | RESOLVED | ScoDoc 9, API en lecture seule. |
| 6 | Décision du jury en semestre pair ? | RESOLVED | A / NA, plus une note configurable, plus un texte. |
| 7 | Évaluation des 5 critères ? | RESOLVED | Même échelle NACQ → dépassé, même règle d'axes. |
| 8 | Téléphones pendant le jeu ? | RESOLVED | Oui : dépôt direct depuis le téléphone. |
| 9 | Quiz et questionnaires ? | RESOLVED | Dans Jalonia (import de banques GIFT). |
| 10 | Format exact de l'export Orébut et disponibilité du référentiel PN 2027 (CE et niveaux absents de la pré-version) ? Lecture possible depuis ScoDoc 9 ? | OPEN | à vérifier |
| 11 | Moodle LTI et Apogée/Pégase sont-ils indispensables au pilote si ScoDoc fournit les inscriptions ? Proposition : ScoDoc et CSV au MVP, le reste juste après. | OPEN | — |
| 12 | Combien de temps conserver le PAÉ après la sortie de l'étudiant (DPO) ? | OPEN | — |
| 13 | Le stage ou l'alternance est-il déclaré par l'étudiant, ou créé par l'équipe (ou importé, ex. depuis MonStage) ? Le tuteur entreprise doit-il pouvoir déposer un retour (trace) ? | EN PARTIE TRANCHÉ (2026-12-10) | déclaré par l'étudiant ou importé. **Évaluation conjointe** : le tuteur donne un retour par AC, consultatif (la validation reste aux enseignants responsables), **après le pilote** ; il faudra une connexion hors CAS (lien signé à durée limitée), à concevoir avec la sécurité |
| 14 | Une situation personnelle doit-elle être validée (« reconnue ») par un enseignant avant d'apparaître dans un PAÉ final ? | OPEN | proposition : non, le jury juge la preuve |
