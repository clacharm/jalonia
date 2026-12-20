# Méthodes d'analyse réflexive dans Jalonia

> Guide destiné aux équipes pédagogiques et aux étudiants. Version de travail
> du 2026-12-10.

La démarche PAÉ demande à l'étudiant de *documenter et argumenter sa
trajectoire* en analysant ses traces : les questions « qui, quand, quoi, où »
pour contextualiser, puis « pourquoi, comment » pour prouver (PN 2027,
§ 3). Les méthodes ci-dessous structurent ce travail. Dans Jalonia, chacune
prend la forme d'un **guide de réflexion** : une suite d'étapes et de
questions dont les réponses sont enregistrées une à une.

| Méthode | Pour quoi faire | Seul ou en groupe | Durée | Dans Jalonia |
|---|---|---|---|---|
| [Cycle de Gibbs](#1-cycle-de-gibbs-adapte) | Prendre du recul sur une situation vécue | Seul | 15-30 min | MUST, par défaut |
| [5 Pourquoi](#2-5-pourquoi-analyse-de-la-cause-racine) | Remonter à la cause racine d'un échec ou d'un écart | Seul ou en équipe | 10-20 min | MUST |
| [Ishikawa (5M)](#3-diagramme-dishikawa-5m) | Classer les causes possibles d'un problème | En équipe | 20-40 min | SHOULD, avec les 5 Pourquoi |
| [QQOQCCP](#4-qqoqccp) | Décrire complètement une situation ou un problème | Seul | 10 min | SHOULD |
| [Retour d'expérience (RETEX)](#5-retour-dexperience-retex) | Tirer les leçons d'un projet ou d'une SAÉ | Seul ou en équipe | 30-45 min | SHOULD |
| [Incident critique](#6-incident-critique) | Analyser un moment précis qui a fait basculer la situation | Seul | 15 min | COULD |
| [ALACT (Korthagen)](#7-alact-korthagen) | Construire une autre façon d'agir et la tester | Seul | 20 min | COULD |
| [GEASE](#8-gease--groupe-dentrainement-a-lanalyse-de-situations-educatives) | Comprendre une situation vécue grâce aux regards croisés d'un groupe | En groupe (séance animée) | 1 h 45 | SHOULD |
| [CODEV](#9-codev--groupe-de-codeveloppement-professionnel) | Trouver des pistes d'action sur un problème ou un projet grâce à un groupe de pairs | En groupe (séance animée) | 1 h 15 à 2 h | SHOULD |

Le département choisit les méthodes proposées, peut modifier leurs questions
et en créer d'autres (voir « Créer une méthode », en fin de document).

---

## 1. Cycle de Gibbs (adapté)

**Origine.** Graham Gibbs, *Learning by Doing* (1988). C'est un cycle en six
étapes, très utilisé pour la pratique réflexive dans les formations
professionnelles.

**Quand l'utiliser.** Après une situation marquante : une séance de SAÉ, une
semaine de stage, une soutenance, un conflit dans l'équipe, une réussite
inattendue. C'est la méthode par défaut de « l'analyse de pratique »
individuelle.

**Étapes et questions guides.**

1. **Description.** Que s'est-il passé ? (faits, sans jugement)
2. **Ressenti** (facultatif). Comment l'ai-je vécu ?
3. **Évaluation.** Qu'est-ce qui était réussi ? Qu'est-ce qui était raté ?
4. **Analyse.** Pourquoi ? Quelles causes : techniques, organisation,
   connaissances, communication ?
5. **Conclusion.** Qu'aurais-je pu faire autrement ?
6. **Plan d'action.** Que ferai-je la prochaine fois dans une situation
   semblable ?

**Exemple GEII.** En SAÉ 1.02, la mesure en sortie du filtre est fausse
depuis une heure. L'étape 4 fait apparaître que la sonde était réglée en
×10 sans que l'oscilloscope le soit. L'étape 6 donne : « je vérifie la
chaîne de mesure (sonde, calibre, couplage) avant toute mesure ».

**Lien avec le PN.** Les étapes 3 à 6 alimentent directement les critères
*retour critique* et *capacité d'adaptation* de la démonstration de niveau.

---

## 2. 5 Pourquoi (analyse de la cause racine)

**Origine.** Méthode issue du système de production de Toyota (Taiichi Ohno),
devenue un outil de base de la qualité et de la maintenance industrielle.

**Quand l'utiliser.** Quand un résultat n'est pas celui attendu : une panne,
un prototype qui ne fonctionne pas, un retard de livrable, un test raté. La
méthode évite de s'arrêter au premier symptôme. Elle est particulièrement
adaptée aux compétences *Vérifier* et *Maintenir*.

**Étapes.**

1. **Énoncer le problème** de façon factuelle et mesurable (« le moteur ne
   démarre pas à la mise sous tension », et non « ça ne marche pas »).
2. **Demander « Pourquoi ? »** et répondre par un fait vérifié. Recommencer
   sur cette réponse, en général jusqu'à cinq fois, ou jusqu'à atteindre une
   cause sur laquelle on peut agir.
3. **Identifier la cause racine** : la dernière réponse qui explique toute la
   chaîne et sur laquelle on a prise.
4. **Définir l'action corrective** (sur la cause racine) et, si possible,
   **l'action préventive** (pour que cela ne se reproduise pas).
5. **Vérifier** : qu'est-ce qui montrera que l'action a fonctionné ?

**Exemple GEII.**

| | Question | Réponse |
|---|---|---|
| Problème | — | La carte ne communique pas en I²C avec le capteur. |
| Pourquoi 1 | Pourquoi pas de communication ? | Le capteur ne répond pas (pas d'ACK à l'oscilloscope). |
| Pourquoi 2 | Pourquoi pas d'ACK ? | L'adresse envoyée est 0x90 au lieu de 0x48. |
| Pourquoi 3 | Pourquoi cette adresse ? | J'ai saisi l'adresse 8 bits de la datasheet, alors que la bibliothèque attend l'adresse sur 7 bits. |
| Pourquoi 4 | Pourquoi cette confusion ? | Je n'ai pas lu la documentation de la bibliothèque, seulement l'exemple. |
| Cause racine | | Absence de vérification du format attendu par la bibliothèque. |
| Action | | Corriger l'adresse ; à l'avenir, vérifier la convention d'adressage dans la doc de l'API avant d'écrire le code. |

**Points de vigilance.**
- Chaque réponse doit être un **fait vérifié**, pas une supposition.
- On s'arrête quand on atteint une cause **sur laquelle on peut agir**. Cinq
  est un ordre de grandeur, pas une règle.
- Ne pas viser une personne (« parce que Paul s'est trompé ») mais un
  processus, une méthode ou une connaissance.
- Un problème peut avoir **plusieurs chaînes de causes**. Dans ce cas, il
  faut une chaîne par cause, ou un diagramme d'Ishikawa d'abord.

**Dans Jalonia.** C'est une étape répétable : on ajoute un « Pourquoi ? »
tant que nécessaire, de 1 à 7. On marque ensuite la cause racine, puis on
rédige l'action corrective, l'action préventive et le moyen de vérification.
Une analyse menée en équipe est partagée avec chaque membre comme une trace
d'équipe. Chacun ajoute ensuite *sa* conclusion personnelle.

---

## 3. Diagramme d'Ishikawa (5M)

**Origine.** Kaoru Ishikawa, outil de la qualité, aussi appelé « diagramme
causes-effet » ou « arête de poisson ».

**Quand l'utiliser.** Avant les 5 Pourquoi, quand les causes possibles sont
nombreuses : il faut d'abord les recenser, souvent en équipe.

**Étapes.**
1. Énoncer l'effet (le problème).
2. Recenser les causes possibles dans les cinq familles :
   - **Matière** : composants, matériaux, données d'entrée ;
   - **Matériel** : instruments, outils, machines, logiciels ;
   - **Méthode** : procédure, mode opératoire, organisation ;
   - **Main-d'œuvre** : compétences, formation, communication dans
     l'équipe ;
   - **Milieu** : environnement, contraintes, perturbations.
3. Retenir les causes les plus probables, puis appliquer les 5 Pourquoi à
   chacune.

**Dans Jalonia.** Chaque cause saisie est classée dans une des 5 familles. On
peut lancer une chaîne « 5 Pourquoi » à partir d'une cause retenue.

---

## 4. QQOQCCP

**Origine.** Outil classique de description d'un problème, en qualité et en
gestion de projet : Qui ? Quoi ? Où ? Quand ? Comment ? Combien ? Pourquoi ?

**Quand l'utiliser.** Pour décrire complètement une situation avant de
l'analyser. Il prolonge la contextualisation du PN (qui, quand, quoi, où) avec
« comment », « combien » (quantités, coûts, durées, mesures) et « pourquoi »
(enjeu).

**Questions guides.** Qui est concerné, et quelle était ma part ? Quoi :
quel problème, quelle tâche ? Où ? Quand, combien de temps ? Comment cela
s'est-il manifesté ou déroulé ? Combien : quelles grandeurs, quels écarts
mesurés ? Pourquoi est-ce important ?

---

## 5. Retour d'expérience (RETEX)

**Origine.** Pratique industrielle de fin de projet (« lessons learned »).

**Quand l'utiliser.** À la fin d'une SAÉ, d'un projet ou d'un stage, seul ou
en équipe.

**Étapes et questions guides.**
1. **Prévu.** Quels étaient les objectifs, le planning, le résultat
   attendu ?
2. **Réalisé.** Qu'avons-nous obtenu ?
3. **Écarts.** Quelles différences, et pourquoi ? (on peut lancer des
   5 Pourquoi sur un écart)
4. **Ce qui a bien marché** et qu'on refera.
5. **Ce qu'on changera** la prochaine fois.
6. **Ce que j'en retiens personnellement** (individuel, même après un RETEX
   d'équipe).

**Dans Jalonia.** Les étapes 1 à 3 prennent la forme d'un tableau
« prévu / réalisé / écart ».

---

## 6. Incident critique

**Origine.** Technique de l'incident critique (John C. Flanagan, 1954).

**Quand l'utiliser.** Pour un moment court et décisif : une décision prise
sous contrainte, une remarque d'un client, un imprévu en stage.

**Questions guides.** Quel a été le moment précis ? Que s'est-il passé juste
avant ? Qu'ai-je fait, et pourquoi ? Quelle en a été la conséquence ? Qu'est-ce
que ce moment m'apprend sur ma pratique ?

---

## 7. ALACT (Korthagen)

**Origine.** Fred Korthagen : modèle en cinq phases issu de la formation des
enseignants, transposable à toute pratique professionnelle.

**Phases et questions guides.**
1. **Action.** Qu'ai-je fait ?
2. **Retour sur l'action.** Que voulais-je, que pensais-je ? Qu'ont fait,
   voulu ou pensé les autres ?
3. **Prise de conscience des aspects essentiels.** Quel est le point clé ?
4. **Alternatives.** Quelles autres façons d'agir ? Avantages et
   inconvénients de chacune ?
5. **Essai.** Laquelle vais-je tester, et quand ? (c'est la nouvelle
   action, qui relance le cycle)

---

## 8. GEASE : groupe d'entraînement à l'analyse de situations éducatives

### Origine

Le GEASE a été conçu par **Yveline Fumat et Jean-Bernard Paturet**
(Université Paul-Valéry, Montpellier) en 1992, pour la formation des
enseignants. Il est transposable à d'autres milieux professionnels. En BUT,
il permet d'analyser en groupe une situation vécue en SAÉ, en stage ou en
alternance.

### Principe

Un participant raconte une situation qui lui a posé problème. Le groupe ne
juge pas et ne donne pas de conseils : il cherche à **comprendre**, en
croisant les regards. L'animateur garantit un **cadre strict** : des phases,
des rôles et des règles.

### Les quatre règles

1. **Confidentialité** : ce qui est dit dans le groupe reste dans le groupe.
2. **Droit de non-réponse** du narrateur.
3. **Confiance** : écouter et comprendre, sans juger.
4. **Acceptation du cadre** et implication de chacun.

### Les rôles

| Rôle | Ce qu'il fait |
|---|---|
| **Animateur** (enseignant formé) | Présente les objectifs et le déroulé, fait respecter le cadre et les temps, aide au choix du cas. Note les hypothèses au tableau en phase 3. |
| **Narrateur** (un étudiant volontaire) | Expose sa situation sans être interrompu et formule sa question au groupe. Il se tait pendant les phases 2 et 3 : il répond seulement aux questions de la phase 2, puis écoute. |
| **Observateur** (un volontaire) | N'intervient pas. Observe le fonctionnement du groupe et le rapporte en phase 5. |
| **Participants** | Posent des questions, formulent des hypothèses et font un retour final. |

### Le déroulé en six phases (environ 1 h 45)

| Phase | Durée indicative | Contenu |
|---|---|---|
| **0. Choix du cas** | 5-10 min | En binômes ou trinômes, chacun évoque une situation vécue. Le groupe en retient une, et son auteur devient le narrateur. |
| **1. Exposé** | 10 min | Le narrateur raconte la situation, sans être interrompu, et termine par une **question posée au groupe** (« Pourquoi… ? », « Comment comprendre… ? »). |
| **2. Questions d'information** | 30 min | Le groupe pose des questions pour **comprendre les faits**, sans jugement de valeur et sans conseil déguisé (« Tu aurais dû… ? » est interdit). Le narrateur répond ou use de son droit de non-réponse. |
| **3. Hypothèses** | 30 min | Le narrateur se tait et écoute. Chacun propose sa compréhension de la situation (« Je fais l'hypothèse que… »), en explorant plusieurs champs. L'animateur les note au tableau. |
| **4. Réponse du narrateur** | 5 min | Le narrateur dit ce que les hypothèses lui ont apporté et ce qu'il en retire. |
| **5. Retour de l'observateur** | 5 min | L'observateur décrit le fonctionnement du groupe : respect du cadre, qualité des questions, dynamique. |
| **6. Tour de parole** | 10-15 min | Chacun dit ce que le cas lui a appris, ce qu'il retient et ce qu'il va mettre en place. |

### Les champs d'analyse

La méthode d'origine explore cinq champs : **pédagogique, didactique,
institutionnel, sociologique et psychologique**. En BUT GEII, nous proposons
de les adapter ainsi :
- **technique** : choix, méthodes, outils ;
- **organisationnel** : planning, répartition des tâches, procédures ;
- **relationnel** : équipe, client, tuteur, encadrant ;
- **institutionnel** : règles de l'entreprise ou de l'IUT, normes,
  habilitations ;
- **personnel** : motivation, connaissances, ressenti.

### Exemple de situation en BUT

En alternance, un étudiant raconte qu'un technicien de l'entreprise a refait
son câblage sans rien lui dire. Sa question au groupe est : « Pourquoi ne
m'a-t-il pas expliqué ce qui n'allait pas ? ». Les hypothèses peuvent porter
sur les normes internes (institutionnel), la pression de production
(organisationnel), la place de l'alternant dans l'équipe (relationnel) ou un
défaut réel du câblage (technique).

### Conditions de mise en place

- Un groupe de **6 à 12 participants** est l'ordre de grandeur habituel des
  groupes d'analyse de pratique. Ce chiffre est à ajuster par l'équipe : la
  source principale consultée ne précise pas de taille.
- L'animateur doit être **formé** à la méthode : la tenue du cadre est
  décisive.
- La participation au rôle de narrateur est toujours **volontaire**.
- Le contenu des échanges ne fait **jamais** l'objet d'une évaluation.

### Dans Jalonia

- La séance est une **situation de type « analyse de pratique (GEASE) »**,
  avec les participants, l'animateur et l'observateur.
- **Mode animateur** : affichage des phases avec minuteur indicatif, rappel
  des règles et des consignes de chaque phase, projetable en salle.
- **Confidentialité dans l'outil** : Jalonia **n'enregistre pas** les
  échanges du groupe. Ni l'exposé, ni les questions, ni les hypothèses ne
  sont stockés. Le tableau des hypothèses reste au tableau de la salle.
- Seules **deux traces individuelles et privées** sont créées après la
  séance :
  - pour le narrateur : « Ce que les hypothèses m'ont apporté » (phase 4) ;
  - pour chaque participant : « Ce que je retiens et ce que je vais mettre en
    place » (phase 6).

  Ces traces sont visibles du seul étudiant. Il peut ensuite les utiliser
  comme preuve dans son PAÉ, et c'est alors lui qui décide de les montrer.
- La participation (présence, rôle tenu) est enregistrée et peut être
  valorisée, mais elle **n'est pas évaluée**.

---

## 9. CODEV : groupe de codéveloppement professionnel

### Origine

Le codéveloppement professionnel a été conçu au Québec par **Adrien Payette
et Claude Champagne** au début des années 1990 (*Le groupe de codéveloppement
professionnel*, Presses de l'Université du Québec). C'est une méthode
d'apprentissage entre pairs, très répandue en entreprise et dans la fonction
publique. En France, elle est notamment portée par l'Association française
de codéveloppement professionnel.

### Principe

Un participant, le **client**, apporte un problème, une préoccupation ou un
projet **actuel** sur lequel il doit agir. Les autres, les **consultants**,
l'aident à y voir clair puis lui proposent des pistes. Le client repart avec
**son propre plan d'action**. Chacun apprend en aidant l'autre.

### Les rôles

| Rôle | Ce qu'il fait |
|---|---|
| **Animateur** | Fait respecter le déroulé et le temps, aide le client à formuler sa demande. |
| **Client** (volontaire, change à chaque séance) | Expose son problème, précise ce qu'il attend du groupe, écoute les suggestions, puis construit son plan d'action. |
| **Consultants** (les autres participants) | Questionnent pour comprendre, puis proposent des réactions, des idées et des suggestions. |

### Le déroulé

Les sources décrivent six étapes, souvent complétées par une étape 0 et une
étape 7 :

| Étape | Contenu |
|---|---|
| **0. Choix du client** | Le groupe choisit le sujet qui sera traité. |
| **1. Exposé** | Le client présente son problème ou son projet. |
| **2. Questions de clarification** | Les consultants posent des questions d'information pour bien comprendre. |
| **3. Contrat** | Le client précise ce qu'il attend du groupe : des idées, un avis, une aide pour décider… |
| **4. Réactions et suggestions** | Les consultants partagent leurs idées, expériences et conseils. Le client écoute et note. |
| **5. Synthèse et plan d'action** | Le client dit ce qu'il retient et formule les actions qu'il va engager. |
| **6. Apprentissages** | Chacun, client et consultants, dit ce qu'il a appris. |
| **7. Retour** (à la séance suivante) | Le client raconte ce qu'il a mis en œuvre et ce que cela a donné. |

> Le contenu précis du « contrat » et les durées varient selon les sources.
> À vérifier dans l'ouvrage de Payette et Champagne avant diffusion.

### GEASE ou CODEV ?

Les deux méthodes ont la même structure : un groupe, une situation réelle
apportée par un participant, des phases et des rôles stricts, et la
confidentialité. Mais leur visée est différente.

| | GEASE | CODEV |
|---|---|---|
| **Visée** | **Comprendre** une situation (« pourquoi ? ») | **Agir** sur un problème ou un projet (« comment faire ? ») |
| **Situation** | Passée, déjà vécue | Actuelle ou à venir |
| **Personne centrale** | Le narrateur | Le client |
| **Conseils** | Interdits | Attendus (étape 4) |
| **Ce que produit le groupe** | Des hypothèses de compréhension | Des suggestions d'action |
| **Ce que l'on emporte** | Une compréhension nouvelle de la situation | Un plan d'action, suivi à la séance suivante |
| **Étapes propres** | Hypothèses (narrateur silencieux), retour d'un observateur | Contrat, plan d'action, retour à la séance suivante |
| **Origine** | Formation des enseignants (Montpellier, 1992) | Formation des managers et des professionnels (Québec, années 1990) |
| **En BUT, plutôt pour…** | Revenir sur une situation vécue en stage, en alternance ou en SAÉ, en particulier ses dimensions humaines et organisationnelles | Débloquer un problème en cours (projet, SAÉ, stage) ou préparer une démarche (recherche d'alternance, poursuite d'études) |

On peut les combiner. Un GEASE en BUT2 aide à comprendre une situation
d'alternance difficile. Un CODEV en BUT3 aide un étudiant à construire son
plan d'action pour un projet de fin d'études.

### Dans Jalonia

- La séance est une situation de type « analyse de pratique (CODEV) ». Elle
  utilise le **même moteur de séance collective** que le GEASE : phases,
  rôles, minuteur et mode animateur projetable.
- **Même confidentialité** : les échanges ne sont pas enregistrés.
- Traces individuelles et privées :
  - pour le client, **son plan d'action** (étape 5). Il peut le relier à ses
    axes d'amélioration et le mettre à jour à l'étape 7 ;
  - pour chaque participant, **ce que j'ai appris** (étape 6).
- La séance n'est pas évaluée.

---

## Créer une méthode

Un guide de réflexion se compose d'étapes. Chaque étape contient des
questions, et chaque question a un type :

| Type | Exemple |
|---|---|
| Texte | « Que s'est-il passé ? » |
| Étape répétable | « Pourquoi ? », de 1 à 7 fois, avec marquage de la cause racine |
| Choix dans une liste | Famille d'Ishikawa (5M) ; champ d'analyse GEASE |
| Tableau | Prévu / réalisé / écart (RETEX) |
| Lien vers une trace | « Quelle trace illustre ce point ? » |

Chaque question peut être obligatoire ou facultative, et avoir une aide (par
exemple une bonne réponse). Les guides sont **versionnés** : modifier une
méthode ne change pas les analyses déjà rédigées.

## Sources

- PN 2027 GEII, Cadre général, § 3 « La démarche PAÉ » (pré-version non
  validée CCN).
- EPALE, M. Lamy, « Le groupe d'entraînement à l'analyse de situations
  éducatives (GEASE), un outil… » (2015) :
  <https://epale.ec.europa.eu/fr/resource-centre/content/le-groupe-dentrainement-lanalyse-de-situations-educatives-gease-un-outil>.
  C'est la source principale pour l'origine, les règles, les rôles, les
  phases et les durées du GEASE.
- Gibbs G., *Learning by Doing: A Guide to Teaching and Learning Methods*,
  1988.
- Ohno T., *Toyota Production System*, 1988 (5 Pourquoi).
- Ishikawa K., *Guide to Quality Control*, 1968 / 1976.
- Flanagan J. C., « The critical incident technique », *Psychological
  Bulletin*, 1954.
- Korthagen F., *Linking Practice and Theory*, 2001 (modèle ALACT).
- Payette A., Champagne C., *Le groupe de codéveloppement professionnel*,
  Presses de l'Université du Québec, 1997 (CODEV).
- CEDIP, fiche « Le codéveloppement professionnel » (terminologie client,
  consultants, animateur) :
  <https://www.cmvrh.developpement-durable.gouv.fr/IMG/pdf/Fiche_EL50_cle78885b.pdf>.

> Les références autres que le PN et EPALE sont des ouvrages classiques cités
> de mémoire, à vérifier avant toute diffusion.
