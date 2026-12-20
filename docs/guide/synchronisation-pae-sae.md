# Synchronisation PAÉ / SAÉ : description fonctionnelle

> Proposition de travail du 2026-12-11, issue d'un brainstorm de l'équipe
> pédagogique GEII. **À valider.** Les règles du PN 2027 citées viennent d'une
> pré-version GEII non validée par la CCN.
>
> Diaporama de présentation (5 diapositives) : [`synchronisation-pae-sae.pptx`](synchronisation-pae-sae.pptx).

Chaque semestre, deux SAÉ menées en parallèle alimentent le PAÉ de chaque
étudiant. Les traces arrivent au fil de l'eau dans un livret de bord
individuel, et leur transformation en preuves est validée au fil de l'eau.
Des rendez-vous PAÉ jalonnent le semestre, chacun avec un retour de 1 ou 2 axes
d'amélioration. Le PAÉ est évalué en semestre pair, après la fin des SAÉ.
Chaque SAÉ garde sa propre évaluation technique.

## 1. Calendrier de l'année

![Les SAÉ alimentent le PAÉ, avec un retour à chaque rendez-vous](img/synchronisation-pae-sae.png)

La frise n'est pas à l'échelle. Version imprimable : [PDF](img/synchronisation-pae-sae.pdf). Source TikZ : [`img/synchronisation-pae-sae.tex`](img/synchronisation-pae-sae.tex) (`pdflatex`, puis `pdftoppm -png -r 150 -singlefile` pour régénérer le PNG).

| Moment | S1 (semestre impair) | S2 (semestre pair) |
|---|---|---|
| Début | Séminaire : objectifs opérationnels des SAÉ 1 et 2, présentation des grilles | À décider (voir § 7) |
| En continu | Livret de bord ; transformation trace → preuve validée au fil de l'eau | Idem |
| Rendez-vous PAÉ | Aux 3/4 du semestre, puis bilan de fin de S1 | Au 1/3, puis aux 2/3 du semestre |
| Fin de chaque SAÉ | Évaluation technique (oral technique ou revue, individuel) | Idem |
| Après les SAÉ | — | Évaluation du PAÉ : oral individuel, grille ciblée, décision A / NA |

Chaque rendez-vous PAÉ suit le même déroulé :

1. l'étudiant remplit son auto-évaluation ;
2. l'enseignant remplit la grille de suivi ;
3. les deux confrontent leurs lectures lors d'échanges critiques ;
4. le rendez-vous se termine par 1 ou 2 axes d'amélioration.

Il y a donc 2 retours en S1 et 3 en S2, le dernier étant l'évaluation du PAÉ.

## 2. Rôles

| Qui | Ce qu'il fait |
|---|---|
| Étudiant | Tient son livret de bord, dépose ses traces, les transforme en preuves, remplit son auto-évaluation avant chaque rendez-vous |
| Responsable de SAÉ | Présente les objectifs de sa SAÉ, mène l'évaluation technique. Il est aussi responsable du PAÉ de ses étudiants : il valide la transformation des traces en preuves, mène les rendez-vous PAÉ et remplit la grille de suivi |
| Jury de l'oral PAÉ | Évalue le PAÉ en S2 avec la grille ciblée (composition à définir, voir § 7) |

La validation porte sur la **transformation d'une trace en preuve**. Elle se
fait dans le PAÉ et ne repasse pas par l'évaluation de la SAÉ.

## 3. Outils

| Outil | Qui | Quand | Rôle |
|---|---|---|---|
| Livret de bord | Étudiant, individuel (papier ou Jalonia) | Tout le semestre | Garder les traces et les choix faits au fil des SAÉ |
| Auto-évaluation | Étudiant | Avant chaque rendez-vous PAÉ | Se positionner sur chaque AC : non abordé / en cours / acquis |
| Grille (§ 4) | Enseignant ; jury à l'évaluation finale | À chaque rendez-vous PAÉ | Donner un niveau par AC et 1 ou 2 axes. Grille de suivi en S1, grille ciblée en S2 |
| Échanges critiques | Étudiant et enseignant | À chaque rendez-vous PAÉ | Confronter l'auto-évaluation et la grille de suivi |
| Évaluation technique | Responsable de SAÉ | Fin de chaque SAÉ | Évaluer le travail technique de la SAÉ, hors grille PAÉ |

## 4. Grilles : une version pour le S1, une pour le S2

Le S1 a une grille de suivi, sans décision. Le S2 a une grille ciblée, qui
prépare puis porte l'évaluation du PAÉ. Les deux suivent les mêmes règles :

- une grille par étudiant et par compétence, nourrie par les traces des deux
  SAÉ du semestre ; la même feuille sert à tous les rendez-vous du semestre,
  pour voir la progression ;
- un en-tête écrit une fois : étudiant, compétence et niveau, les deux SAÉ,
  les composantes essentielles (CE) de la compétence en rappel ;
- deux échelles : l'étudiant se positionne en « non abordé », « en cours » ou
  « acquis » ; l'enseignant juge en « NACQ », « en cours », « acquis » ou
  « dépassé » ;
- 2 axes au plus par rendez-vous : 0 si le niveau d'ensemble est « dépassé »,
  1 s'il est « acquis », 2 sinon ; chaque axe dit ce que l'étudiant doit faire ;
- la grille s'appuie sur les preuves déjà validées ; l'évaluation technique
  des SAÉ n'y passe pas.

### 4.1 Grille de suivi : S1

Elle sert à suivre, sans décision ni note. Elle couvre tous les AC visés par
la SAÉ 1 et la SAÉ 2, et sert aux deux rendez-vous du semestre.

**Bloc 1 : AC des deux SAÉ.** Dans chaque colonne de rendez-vous, on écrit le
positionnement de l'étudiant puis le niveau donné par l'enseignant.

| AC | Critères observables | Traces ou preuves (SAÉ 1, SAÉ 2) | Aux 3/4 : étudiant / enseignant | Bilan : étudiant / enseignant |
|---|---|---|---|---|
| AC x.01 | 2 ou 3 comportements ou productions que l'on peut constater | SAÉ 1 : … ; SAÉ 2 : … | | |
| AC x.02 | | | | |
| AC x.03 | | | | |
| AC x.04 | | | | |

**Bloc 2 : échanges critiques.** On note seulement les AC où l'étudiant et
l'enseignant ne voient pas la même chose.

| Rendez-vous | AC où les lectures divergent | Ce qui explique l'écart | Ce que l'étudiant en retient |
|---|---|---|---|
| Aux 3/4 | | | |
| Bilan | | | |

**Bloc 3 : axes d'amélioration.** 2 au plus par rendez-vous. Au bilan, on
commence par vérifier si les axes des 3/4 ont été traités.

| Rendez-vous | Axe | Action à mener | Dans quelle situation | Comment vérifier | Traité ensuite ? |
|---|---|---|---|---|---|
| Aux 3/4 | 1 | | | | oui / en partie / non |
| Aux 3/4 | 2 | | | | |
| Bilan | 1 | | | | vérifié au 1/3 du S2 |
| Bilan | 2 | | | | |

### 4.2 Grille ciblée : S2

Elle porte sur un nombre d'AC fixé à l'avance. Les rendez-vous au 1/3 et aux
2/3 préparent l'évaluation finale, qui se fait sur la même feuille. L'en-tête
ajoute la liste des AC ciblés, la date de l'oral et les membres du jury.

**Bloc 1 : AC ciblés.** Seules les preuves déjà validées peuvent être retenues.

| AC ciblé | Critères observables | Preuves validées retenues | Au 1/3 : étudiant / enseignant | Aux 2/3 : étudiant / enseignant | Évaluation finale : étudiant / jury |
|---|---|---|---|---|---|
| AC ciblé 1 | 2 ou 3 comportements ou productions que l'on peut constater | | | | |
| AC ciblé 2 | | | | | |
| AC ciblé 3 | | | | | |

**Bloc 2 : échanges critiques.** Même principe qu'en S1, à chaque rendez-vous.

| Rendez-vous | AC où les lectures divergent | Ce qui explique l'écart | Ce que l'étudiant en retient |
|---|---|---|---|
| Au 1/3 | | | |
| Aux 2/3 | | | |
| Évaluation finale | | | |

**Bloc 3 : démonstration (évaluation finale seulement).** Les 5 critères du
PN, appréciés sur les preuves et l'oral.

| Critère | Question posée | Ce qui a été observé à l'oral | Niveau donné par le jury |
|---|---|---|---|
| Résultat | Ce qui a été produit répond-il à l'attendu ? | | |
| Démarche | Comment l'étudiant a-t-il procédé ? | | |
| Justification | Pourquoi ces choix ? | | |
| Retour critique | Quelles limites, quelles améliorations ? | | |
| Capacité d'adaptation | Que fait-il face à un imprévu, ou dans une autre situation ? | | |

**Bloc 4 : décision (évaluation finale seulement).**

| Compétence | Décision A / NA | Note (si le département l'active) | Appréciation |
|---|---|---|---|
| | | | |

Aide au jugement, à valider : « A » suppose tous les AC ciblés au moins
« acquis » et aucun critère du bloc 3 en « NACQ ». Le jury décide, rien n'est
calculé.

**Bloc 5 : axes d'amélioration.** 2 au plus par rendez-vous. Ceux de
l'évaluation finale forment le plan d'action pour l'année suivante.

| Rendez-vous | Axe | Action à mener | Dans quelle situation | Comment vérifier | Traité ensuite ? |
|---|---|---|---|---|---|
| Au 1/3 | 1 | | | | oui / en partie / non |
| Au 1/3 | 2 | | | | |
| Aux 2/3 | 1 | | | | |
| Aux 2/3 | 2 | | | | |
| Évaluation finale | 1 | | | | vérifié l'année suivante |
| Évaluation finale | 2 | | | | |

### 4.3 Ce qui distingue les deux grilles

| | Grille de suivi S1 | Grille ciblée S2 |
|---|---|---|
| Rôle | Suivre, sans décision | Préparer, puis évaluer |
| AC | Tous les AC des deux SAÉ | AC ciblés, en nombre fixé à l'avance |
| Rendez-vous | Aux 3/4, bilan | Au 1/3, aux 2/3, évaluation finale |
| Colonne enseignant | Responsable de SAÉ | Responsable de SAÉ, puis le jury à l'évaluation finale |
| Traces | Traces ou preuves | Preuves validées seulement |
| 5 critères du PN | Non | Oui, à l'évaluation finale |
| Décision | Aucune | A / NA par compétence |
| Axes | 2 au plus par rendez-vous, soit 4 au plus | 2 au plus par rendez-vous, soit 6 au plus |

## 5. Évaluation

- **SAÉ** : chaque SAÉ a son évaluation technique, individuelle, en fin de
  SAÉ. La note de SAÉ reste gérée dans ScoDoc.
- **PAÉ en S1** : pas d'évaluation sommative (PN 2027). Les rendez-vous sont
  formatifs.
- **PAÉ en S2** : oral individuel après la fin des SAÉ, avec la grille ciblée.
  Le jury rend une décision A / NA par compétence, et une note si le
  département l'active.
- La pondération entre la note de SAÉ et l'évaluation du PAÉ en S2 reste à
  fixer. Le schéma de brainstorm prévoyait 50 / 50.

## 6. Correspondance avec Jalonia

| Élément du dispositif | Dans Jalonia | Écart ou réglage |
|---|---|---|
| SAÉ, séminaire, rendez-vous | Situation (SAÉ, séance) et ses sessions datées | Aucun |
| Livret de bord | Traces déposées dans la situation SAÉ et contextualisées ; carnet de suivi demandé le 2026-12-11 | Le carnet de suivi reste à construire |
| Auto-évaluation | Positionnement de l'étudiant par AC | Aucun |
| Grille de suivi | Évaluation d'AC par l'enseignant, critères observables, grille versionnée | La grille versionnée reste à construire |
| Axes d'amélioration | Règle d'axes configurable par département | Régler à 2 au plus (défaut : 2 à 3 en NACQ) |
| Échanges critiques | Écart positionnement / évaluation, commentaires | Aucun |
| Validation trace → preuve | Preuve soumise puis validée par le responsable de SAÉ (`situation_lead`) | Conforme : le responsable de SAÉ est aussi responsable du PAÉ. Règle à arrêter pour une preuve qui mêle des traces des deux SAÉ |
| Évaluation technique de SAÉ | Grille multi-SAÉ (brouillon) ; note dans ScoDoc | Jalonia ne calcule pas de note de SAÉ |
| Évaluation du PAÉ (S2) | PAÉ final figé, jury : 5 critères, décision A / NA, note activable, texte | Aucun |

Sources : [spécification](../specs/01-specification.md), brouillon de grille
multi-SAÉ et décisions du projet des 10 et 11 décembre 2026.

## 7. Points ouverts

- [ ] Séminaire de début de S2 pour présenter les objectifs des SAÉ 3 et 4 ?
- [ ] Placement du bilan de fin de S1 et dates des évaluations de SAÉ.
- [ ] Composition du jury de l'oral PAÉ et nombre d'AC ciblés en S2.
- [ ] Preuve qui mêle des traces des deux SAÉ : lequel des deux responsables la valide ?
- [ ] Pondération entre note de SAÉ et évaluation du PAÉ en S2.
- [ ] Critères observables : qui les écrit (fournis en BUT1, puis co-construits ?).
- [ ] Positionnement initial au séminaire, pour avoir un point de départ à la progression.
- [ ] Grilles à affiner.
- [ ] Volume horaire à recalculer pour ce calendrier (annexe B).

## Annexe A : analyse du schéma de brainstorm

Le schéma de départ ne portait que sur une SAÉ : sujet, séminaire, livret de
bord, deux rendez-vous, oral technique, puis oral PAÉ noté à 50 %. Son analyse
a conduit au dispositif décrit plus haut. État de chaque point relevé :

| # | Constat sur le schéma de départ | État dans le dispositif actuel |
|---|---|---|
| 1 | Note PAÉ à 50 % sans semestre précisé, alors que le PN exclut une note en S1 | Résolu : PAÉ formatif en S1, évalué en S2 |
| 2 | Oral PAÉ rattaché à une seule SAÉ | Résolu : deux SAÉ alimentent le PAÉ, évalué après elles |
| 3 | Grille de suivi sans échelle ni axes | Résolu : échelles définies, 1 ou 2 axes |
| 4 | Grille notée « groupe » alors que les niveaux sont individuels | Résolu : niveaux individuels |
| 5 | RDV 2 sans contenu | Résolu : chaque rendez-vous a le même déroulé |
| 6 | Livret de bord arrêté au RDV 1 | Résolu : tenu tout le semestre |
| 7 | Pas d'étape trace → preuve | Résolu : validation au fil de l'eau |
| 8 | Retour qui s'arrête à la note | Résolu : axes à chaque rendez-vous ; ceux de l'évaluation finale forment le plan d'action |
| 9 | Grille de l'oral PAÉ non définie | Résolu : bloc B, 5 critères du PN |
| 10 | Rôles non nommés | En partie : responsable de SAÉ = responsable PAÉ ; jury à définir |
| 11 | Première auto-évaluation tardive | Ouvert : positionnement initial à prévoir |
| 12 | Une colonne CE par AC, alors que les CE sont rattachées à la compétence | Résolu : CE en en-tête |

## Annexe B : volume horaire du schéma de brainstorm

Estimation faite pour le schéma de départ (une SAÉ, 2 rendez-vous, 2 oraux),
pour un groupe de 24 étudiants en équipes de 4 et un jury de 2 enseignants.
**À recalculer pour le calendrier actuel.**

| Activité | Hypothèse | En présence (h) | Hors présence (h) |
|---|---|---|---|
| Séminaire | 2 h, groupe entier, 1 enseignant | 2,0 | |
| Lecture des livrets et auto-évaluations avant le RDV 1 | 24 × 15 min | | 6,0 |
| RDV 1 | 6 équipes × 30 min | 3,0 | |
| Préparation du RDV 2 | 24 × 5 min | | 2,0 |
| RDV 2 | 6 équipes × 20 min | 2,0 | |
| Oral technique ou revue | 24 × (15 + 5) min, 1 enseignant | 8,0 | |
| Lecture des PAÉ finaux | 24 × 10 min × 2 | | 8,0 |
| Oral PAÉ | 24 × (15 + 5) min × 2 | 16,0 | |
| **Total** | | **31,0** | **16,0** |

Soit environ 47 h d'enseignant par groupe de 24. Le poste le plus lourd est
l'oral PAÉ à deux examinateurs.
