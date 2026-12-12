"""Contenu de la base de démonstration : équipe, SAÉ et travail d'étudiants factices de BUT1 et de BUT2.

Tout est inventé : NIP ``99…``, courriels ``example.org``, noms tirés au hasard.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime

from apps.authz.roles import Role

from . import images

DEPARTMENT = ("GEII", "Génie électrique et informatique industrielle")
YEAR = "2026-2027"
SEMESTER = 1

FRANCK, EDOUARD, MARCELLE, LORRAINE = "99000101", "99000102", "99000103", "99000105"
NATHAN, THEO = "99000201", "99000205"  # BUT2, parcours ESE


@dataclass(frozen=True)
class Staff:
    username: str
    first_name: str
    last_name: str
    role: str
    # Périmètre : ("department", ""), ("situation", clé de SAÉ), ("competence", numéro), ("group", nom).
    scope: tuple[str, str]


STAFF = [
    Staff("demo.direction", "Isabelle", "Fournier", Role.DIRECTOR, ("department", "")),
    Staff("demo.sae101", "Julien", "Fabre", Role.SITUATION_LEAD, ("situation", "sae101")),
    Staff("demo.sae102", "Nadia", "Benali", Role.SITUATION_LEAD, ("situation", "sae102")),
    Staff("demo.verifier", "Thomas", "Roux", Role.COMPETENCE_LEAD, ("competence", "2")),
    Staff("demo.referent", "Hélène", "Mercier", Role.PAE_REFERENT, ("group", "TD1")),
    Staff("demo.sae301", "Claire", "Dumas", Role.SITUATION_LEAD, ("situation", "sae301")),
    Staff("demo.sae302", "Karim", "Haddad", Role.SITUATION_LEAD, ("situation", "sae302")),
    Staff("demo.tp301", "Inès", "Bertrand", Role.SITUATION_TEACHER, ("situation", "sae301")),
    Staff("demo.admin", "Marc", "Lefèvre", Role.ADMIN, ("department", "")),
]
# Groupes cochés dans « Mes groupes » : filtre par défaut des preuves à examiner. (compte, semestre, groupe)
FOLLOWED_GROUPS = [("demo.tp301", 3, "TP3A"), ("demo.sae301", 3, "TD3")]

DIRECTOR = "demo.direction"
ADMIN = "demo.admin"
# Groupe dont l'opérateur (--operateur, celui qui présente) est le référent PAÉ : celui de Nathan. (semestre, groupe)
OPERATOR_REFERENT_GROUP = (3, "TD3")


@dataclass(frozen=True)
class Sae:
    key: str
    title: str
    description: str
    starts_on: date
    ends_on: date
    outcomes: tuple[str, ...]
    semester: int = 1
    audience_groups: tuple[str, ...] = ()  # noms de groupes du semestre ; rien = tout le semestre
    audience_students: tuple[str, ...] = ()  # NIP


SAES = [
    Sae(
        "sae101",
        "SAÉ 1.01 — Concevoir une alimentation 5 V pour carte de TP",
        "Par binôme : analyse fonctionnelle, choix des composants, prototype sur plaque d'essai "
        "et dossier de fabrication.",
        date(2026, 9, 14),
        date(2026, 11, 6),
        ("AC11.01", "AC11.02", "AC11.03"),
    ),
    Sae(
        "sae102",
        "SAÉ 1.02 — Mesurer et vérifier un montage électronique",
        "Appliquer une procédure de tests et mesures sur l'alimentation de la SAÉ 1.01 "
        "et rédiger le procès-verbal d'essais.",
        date(2026, 11, 9),
        date(2026, 12, 18),
        ("AC12.01", "AC12.02"),
    ),
    Sae(
        "sae301",
        "SAÉ 3.01 — Station de mesure de température connectée",
        "En équipe de trois : choix des capteurs et du microcontrôleur, carte électronique, plan de tests "
        "et validation sur 24 h.",
        date(2026, 9, 7),
        date(2026, 12, 18),
        ("AC21.01", "AC21.02", "AC22.01", "AC22.02"),
        semester=3,
    ),
    Sae(
        "sae302",
        "SAÉ 3.02 ESE — Mise en service du logiciel embarqué",
        "Implanter le logiciel de la station, le flasher et mettre la carte en service selon la procédure. "
        "Réservée au TP3A ; Théo Guérin la rejoint en complément.",
        date(2026, 11, 2),
        date(2026, 12, 18),
        ("AC24.01ESE", "AC24.02ESE"),
        semester=3,
        audience_groups=("TP3A",),
        audience_students=(THEO,),
    ),
]

# Situations professionnelles ajoutées localement par l'administrateur : (compétence, code, intitulé).
PROFESSIONAL_SITUATIONS = [
    ("Concevoir", "SP1.1", "Concevoir la carte électronique d'un produit à partir du besoin d'un client"),
    ("Vérifier", "SP2.1", "Réaliser la recette d'un équipement avant sa livraison"),
    ("Implanter", "SP4.1", "Mettre en service le logiciel embarqué d'un objet connecté"),
]

PERSONAL = {
    "student": FRANCK,
    "title": "Club robotique de l'IUT",
    "description": "Préparation de la Coupe de France de robotique : je m'occupe de la carte de puissance des moteurs.",
    "starts_on": "2026-10-01",
}


@dataclass(frozen=True)
class Attachment:
    name: str
    content: Callable[[], bytes]
    caption: str


@dataclass(frozen=True)
class TraceData:
    key: str
    student: str
    situation: str  # clé de SAÉ, ou "perso"
    when: datetime
    title: str
    body: str
    url: str = ""
    files: tuple[Attachment, ...] = ()
    context: dict[str, str] | None = None
    outcomes: tuple[str, ...] = ()  # AC reliés à la trace
    components: tuple[str, ...] = ()  # CE
    professional: tuple[str, ...] = ()  # codes de situations professionnelles


def _analysis_pdf() -> bytes:
    return images.pdf(
        [
            "Analyse fonctionnelle — alimentation 5 V",
            "SAÉ 1.01 · binôme B4 · jalon 1",
            "",
            "Fonction principale : fournir 5 V continus (500 mA max.)",
            "à la carte de TP à partir du secteur 230 V.",
            "Contraintes : ondulation < 50 mV, protection court-circuit,",
            "encombrement 80 x 60 mm.",
        ]
    )


_PIEUVRE = [
    "Analyse du besoin — alimentation 5 V",
    "SAÉ 1.01 · binôme B7 · jalon 1",
    "",
    "FP1 : alimenter la carte de TP en 5 V à partir du secteur.",
    "FC1 : ondulation < 50 mV ; FC2 : courant 500 mA max. ;",
    "FC3 : protection contre les courts-circuits ; FC4 : 80 x 60 mm.",
]
_NOMENCLATURE = [
    "Dossier de fabrication — nomenclature",
    "",
    "U1  LM7805 (TO-220) + dissipateur 25 °C/W",
    "C1  2200 µF 25 V      C2  100 nF",
    "C3  10 µF 16 V        D1  LED verte + R1 330 Ω",
    "J1  bornier 2 points  F1  fusible 1 A",
    "Perçage : 4 trous M3 à 5 mm des bords.",
]
_COMPARATIF = [
    "Comparatif des microcontrôleurs",
    "",
    "Critère          MCU A     MCU B     MCU C",
    "Wi-Fi intégré    oui       non       oui",
    "Veille           10 µA     2 µA      150 µA",
    "Prix unitaire    3,10 €    1,80 €    4,50 €",
    "Choix : MCU A (Wi-Fi intégré, veille suffisante).",
]
_PLAN_TESTS = [
    "Plan de tests — station de température",
    "",
    "T1 tension 3,3 V à vide et en charge",
    "T2 précision du capteur (étalon, 3 points)",
    "T3 autonomie sur batterie (24 h)",
    "T4 liaison Wi-Fi à 10 m et à travers une cloison",
    "T5 reprise après coupure d'alimentation",
]


def _pdf_lines(lines: list[str], diagram: str | None) -> bytes:
    return images.pdf(lines, diagram)


TRACES = [
    TraceData(
        "proto",
        FRANCK,
        "sae101",
        datetime(2026, 10, 9, 11, 30),
        "Prototype de l'alimentation sur plaque d'essai",
        "Premier montage complet : régulateur LM7805, condensateurs de filtrage et LED témoin.",
        files=(Attachment("IMG_2041.jpg", lambda: images.jpeg(images.breadboard), "Vue de dessus du prototype"),),
        context={
            "who": "En binôme avec Inès. J'ai fait le câblage et le choix des condensateurs ; "
            "Inès a fait le calcul du dissipateur.",
            "when": "Séance de TP du 9 octobre, 3 h.",
            "what": "Réaliser le prototype de l'alimentation 5 V / 500 mA à partir du schéma validé la semaine précédente.",
            "where": "Salle de TP électronique, SAÉ 1.01.",
        },
    ),
    TraceData(
        "analyse",
        FRANCK,
        "sae101",
        datetime(2026, 9, 25, 16, 0),
        "Analyse fonctionnelle de l'alimentation",
        "Diagramme bête à cornes et schéma fonctionnel de niveau 1, rendus au jalon 1.",
        files=(Attachment("analyse-fonctionnelle.pdf", _analysis_pdf, "Version rendue au jalon 1"),),
        context={
            "who": "En binôme ; j'ai rédigé le cahier des charges fonctionnel, Inès a dessiné le schéma.",
            "when": "Semaine du 21 septembre, rendu le 25.",
            "what": "Analyse fonctionnelle demandée au jalon 1 : besoin, fonctions, contraintes.",
            "where": "SAÉ 1.01, travail en autonomie et en TD.",
        },
    ),
    TraceData(
        "journal",
        FRANCK,
        "sae101",
        datetime(2026, 10, 16, 17, 45),
        "Journal : la LED ne s'allumait pas",
        "La LED témoin restait éteinte. J'ai vérifié le sens de la LED, puis mesuré : la résistance de 10 kΩ "
        "était trop forte. Avec 330 Ω, elle s'allume. À retenir : toujours recalculer la résistance de limitation.",
        context={"who": "Seul.", "when": "16 octobre, fin de séance.", "what": "", "where": ""},
    ),
    TraceData(
        "mesure",
        FRANCK,
        "sae102",
        datetime(2026, 11, 20, 10, 15),
        "Mesure de l'ondulation en charge",
        "Ondulation mesurée à 38 mV crête à crête pour 450 mA : conforme au cahier des charges (< 50 mV).",
        files=(
            Attachment(
                "oscillo-ondulation.jpg",
                lambda: images.jpeg(images.oscilloscope),
                "Voie 1 : sortie 5 V (couplage AC), voie 2 : courant de charge",
            ),
        ),
        context={
            "who": "Seul pour la mesure ; procédure commune au groupe TD1.",
            "when": "20 novembre, TP de mesures.",
            "what": "Appliquer la procédure d'essai n° 3 (ondulation en charge) et relever les valeurs dans le PV.",
            "where": "SAÉ 1.02, banc de mesure n° 6.",
        },
    ),
    TraceData(
        "datasheet",
        FRANCK,
        "sae102",
        datetime(2026, 11, 13, 14, 0),
        "Documentation du régulateur LM7805",
        "Fiche technique utilisée pour vérifier la tension de décrochage et la dissipation.",
        url="https://www.ti.com/lit/ds/symlink/lm7800.pdf",
    ),
    TraceData(
        "robot",
        FRANCK,
        "perso",
        datetime(2026, 11, 28, 15, 0),
        "Carte de puissance des moteurs du robot",
        "Choix d'un pont en H pour les deux moteurs de propulsion. Premier essai : un moteur tourne dans le "
        "mauvais sens, inversion des fils.",
        context={
            "who": "Équipe de 5 au club ; je suis responsable de la carte de puissance.",
            "when": "Samedi 28 novembre, après-midi au club.",
            "what": "Câbler et tester la carte de puissance avant la présélection de janvier.",
            "where": "Local du club robotique, IUT.",
        },
    ),
    TraceData(
        "soudure",
        EDOUARD,
        "sae101",
        datetime(2026, 10, 23, 10, 0),
        "Soudure de la carte d'alimentation",
        "Passage du prototype à la carte : 14 soudures, deux reprises sur le connecteur d'entrée.",
        files=(Attachment("carte-soudee.jpg", lambda: images.jpeg(images.solder), "Face soudures, avant nettoyage"),),
        context={
            "who": "Seul, avec l'aide du technicien pour la première soudure.",
            "when": "23 octobre, TP de fabrication.",
            "what": "Souder la carte d'alimentation à partir du typon fourni.",
            "where": "Atelier de câblage, SAÉ 1.01.",
        },
    ),
    TraceData(
        "regulateur",
        EDOUARD,
        "sae101",
        datetime(2026, 10, 2, 9, 0),
        "Choix du régulateur",
        "J'ai hésité entre un LM7805 et un convertisseur à découpage ; le binôme a choisi le LM7805.",
        context={"who": "En binôme avec Lucie.", "when": "2 octobre.", "what": "", "where": ""},
    ),
    TraceData(
        "pieuvre",
        LORRAINE,
        "sae101",
        datetime(2026, 9, 24, 15, 0),
        "Bête à cornes et diagramme pieuvre",
        "Analyse du besoin de l'alimentation : fonctions principales et contraintes, toutes chiffrées.",
        files=(Attachment("analyse-besoin.pdf", lambda: _pdf_lines(_PIEUVRE, "Alimentation"), "Rendu du jalon 1"),),
        context={
            "who": "En binôme avec Adèle ; j'ai fait la pieuvre et chiffré les contraintes.",
            "when": "Semaine du 21 septembre.",
            "what": "Analyse fonctionnelle demandée au jalon 1.",
            "where": "SAÉ 1.01, TD et travail personnel.",
        },
        outcomes=("AC11.01",),
        components=("CE1.01",),
        professional=("SP1.1",),
    ),
    TraceData(
        "dissipateur",
        LORRAINE,
        "sae101",
        datetime(2026, 10, 7, 10, 30),
        "Calcul du dissipateur au tableau",
        "Calcul de la puissance dissipée par le régulateur et choix d'un dissipateur de moins de 37 °C/W.",
        files=(Attachment("tableau.jpg", lambda: images.jpeg(images.whiteboard), "Calcul fait en séance"),),
        context={
            "who": "Seule, puis vérifié avec l'enseignant.",
            "when": "7 octobre, séance de TD.",
            "what": "Dimensionner le dissipateur du LM7805 pour 500 mA.",
            "where": "Salle de TD, SAÉ 1.01.",
        },
        outcomes=("AC11.02",),
        components=("CE1.02",),
    ),
    TraceData(
        "nomenclature",
        LORRAINE,
        "sae101",
        datetime(2026, 11, 4, 17, 0),
        "Dossier de fabrication : nomenclature et plan de perçage",
        "Nomenclature complète avec références fournisseurs, plan de perçage et consignes de câblage.",
        files=(Attachment("dossier-fabrication.pdf", lambda: _pdf_lines(_NOMENCLATURE, None), "Version finale"),),
        context={
            "who": "En binôme ; j'ai rédigé la nomenclature et les consignes.",
            "when": "Fin octobre, rendu le 4 novembre.",
            "what": "Dossier de fabrication remis à l'atelier.",
            "where": "SAÉ 1.01.",
        },
        outcomes=("AC11.03",),
        components=("CE1.02", "CE1.03"),
        professional=("SP1.1",),
    ),
    TraceData(
        "banc",
        LORRAINE,
        "sae102",
        datetime(2026, 11, 19, 14, 0),
        "Relevés au banc : tension et ondulation",
        "Procédure n° 3 appliquée : 5,01 V à vide, 4,96 V et 41 mV d'ondulation à 450 mA.",
        files=(Attachment("banc.jpg", lambda: images.jpeg(images.oscilloscope), "Ondulation à 450 mA"),),
        context={
            "who": "Seule au banc.",
            "when": "19 novembre, TP de mesures.",
            "what": "Appliquer la procédure d'essai et remplir le PV.",
            "where": "SAÉ 1.02, banc n° 4.",
        },
        outcomes=("AC12.01", "AC12.02"),
        components=("CE2.02",),
        professional=("SP2.1",),
    ),
    # --- BUT2, parcours ESE ---
    TraceData(
        "schema-capteur",
        NATHAN,
        "sae301",
        datetime(2026, 9, 30, 16, 0),
        "Schéma de la carte capteur",
        "Schéma complet : capteur de température numérique, microcontrôleur, régulateur 3,3 V et connecteur "
        "de programmation.",
        files=(Attachment("routage.jpg", lambda: images.jpeg(images.pcb), "Routage sous le logiciel de CAO"),),
        context={
            "who": "Équipe de trois ; je suis responsable de la carte.",
            "when": "Fin septembre, revue de conception le 30.",
            "what": "Proposer une solution matérielle répondant au cahier des charges de la station.",
            "where": "SAÉ 3.01.",
        },
        outcomes=("AC21.01",),
        components=("CE1.01",),
        professional=("SP1.1",),
    ),
    TraceData(
        "choix-mcu",
        NATHAN,
        "sae301",
        datetime(2026, 10, 6, 11, 0),
        "Comparatif des microcontrôleurs",
        "Tableau de comparaison de trois microcontrôleurs (consommation, prix, Wi-Fi, outils) et choix argumenté.",
        files=(Attachment("comparatif.pdf", lambda: _pdf_lines(_COMPARATIF, None), "Tableau présenté en revue"),),
        context={
            "who": "Seul pour le comparatif, validé en équipe.",
            "when": "Début octobre.",
            "what": "Justifier le choix du microcontrôleur devant l'équipe et l'enseignante.",
            "where": "SAÉ 3.01, revue de conception n° 2.",
        },
        outcomes=("AC21.02",),
        components=("CE1.02",),
    ),
    TraceData(
        "plan-tests",
        NATHAN,
        "sae301",
        datetime(2026, 10, 20, 9, 0),
        "Plan de tests de la station",
        "Douze essais : alimentation, précision du capteur, autonomie, liaison Wi-Fi, reprise après coupure.",
        files=(Attachment("plan-de-tests.pdf", lambda: _pdf_lines(_PLAN_TESTS, None), "Version 2"),),
        context={
            "who": "Rédigé avec Chloé ; j'ai écrit les essais de précision et d'autonomie.",
            "when": "Octobre.",
            "what": "Identifier les tests nécessaires pour valider la station.",
            "where": "SAÉ 3.01.",
        },
        outcomes=("AC22.01",),
        components=("CE2.02",),
        professional=("SP2.1",),
    ),
    TraceData(
        "courbe",
        NATHAN,
        "sae301",
        datetime(2026, 12, 3, 9, 0),
        "Validation sur 24 h : courbe de température",
        "Enregistrement de 24 h comparé à un thermomètre étalon : écart maximal de 0,4 °C.",
        files=(Attachment("courbe-24h.jpg", lambda: images.jpeg(images.chart), "Température mesurée sur 24 h"),),
        context={
            "who": "Seul pour l'exploitation des mesures.",
            "when": "Du 2 au 3 décembre.",
            "what": "Valider la précision de la station sur une journée complète.",
            "where": "Salle de projet, SAÉ 3.01.",
        },
        outcomes=("AC22.02",),
        components=("CE2.01",),
    ),
    TraceData(
        "mise-en-service",
        NATHAN,
        "sae302",
        datetime(2026, 11, 26, 15, 30),
        "Flashage du logiciel et mise en service",
        "Programmation par la sonde, vérification de la LED de vie, puis contrôle de la remontée des mesures.",
        files=(Attachment("flashage.jpg", lambda: images.jpeg(images.firmware), "Carte reliée à la sonde"),),
        context={
            "who": "Seul, en suivant la procédure de l'équipe.",
            "when": "26 novembre.",
            "what": "Implanter le logiciel et mettre la station en service.",
            "where": "SAÉ 3.02, poste de programmation n° 2.",
        },
        outcomes=("AC24.01ESE", "AC24.02ESE"),
        professional=("SP4.1",),
    ),
    TraceData(
        "notes",
        MARCELLE,
        "sae102",
        datetime(2026, 11, 20, 11, 0),
        "Notes de TP : relevés de tension",
        "Relevés à vide et en charge, à recopier dans le PV.",
    ),
]


@dataclass(frozen=True)
class ProofData:
    student: str
    competence: str  # nom court
    trace: str  # clé de la première trace
    outcomes: tuple[str, ...]
    components: tuple[str, ...] = ()
    analysis: dict[str, str] = field(default_factory=dict)
    more_traces: tuple[str, ...] = ()  # clés des autres traces, éventuellement d'autres SAÉ
    title: str = ""  # sinon le titre de la première trace
    submitted: bool = False  # soumise par l'étudiant
    review: tuple[str, str, str] | None = None  # examen : (compte, validated / rework, commentaire)


PROOFS = [
    ProofData(
        FRANCK,
        "Concevoir",
        "proto",
        ("AC11.02",),
        ("CE1.01",),
        {
            "why": "Le prototype fournit 5,02 V à vide et 4,97 V à 450 mA : l'écart reste sous les 2 % du "
            "cahier des charges.",
            "how": "J'ai comparé un régulateur linéaire et un convertisseur à découpage ; j'ai gardé le LM7805, "
            "plus simple à câbler pour 500 mA, et ajouté un dissipateur après le calcul d'Inès.",
            "mine": "J'ai câblé seul la plaque et choisi les condensateurs : je saurais refaire le "
            "dimensionnement du filtrage.",
        },
        submitted=True,
    ),
    ProofData(
        FRANCK,
        "Concevoir",
        "analyse",
        ("AC11.01",),
        analysis={
            "why": "Les fonctions et les contraintes sont toutes chiffrées (tension, courant, ondulation, encombrement).",
            "how": "",
            "mine": "",
        },
    ),
    ProofData(
        FRANCK,
        "Vérifier",
        "mesure",
        ("AC12.01", "AC12.02"),
        analysis={
            "why": "J'ai suivi la procédure d'essai n° 3 et relevé 38 mV crête à crête, sous le seuil de 50 mV.",
            "how": "Couplage AC sur la voie 1 et sonde de courant sur la voie 2, pour mesurer l'ondulation à "
            "charge connue.",
            "mine": "J'ai réglé seul l'oscilloscope et rempli le PV ; j'ai repéré une erreur de calibre lors du "
            "premier relevé.",
        },
    ),
    ProofData(
        LORRAINE,
        "Concevoir",
        "pieuvre",
        ("AC11.01",),
        ("CE1.01",),
        {
            "why": "Chaque fonction est reliée à une contrainte chiffrée, ce qui rend le cahier des charges vérifiable.",
            "how": "Je suis partie de la bête à cornes, puis j'ai listé les éléments extérieurs pour la pieuvre.",
            "mine": "J'ai trouvé seule la contrainte d'encombrement en mesurant le boîtier de la carte de TP.",
        },
    ),
    ProofData(
        LORRAINE,
        "Concevoir",
        "dissipateur",
        ("AC11.02",),
        ("CE1.02",),
        {
            "why": "Le calcul donne 37,5 °C/W ; le dissipateur choisi (25 °C/W) garde une marge.",
            "how": "J'ai écrit la chaîne thermique jonction, boîtier, air, puis vérifié avec la fiche technique.",
            "mine": "J'ai refait le calcul pour 1 A sans aide pendant la séance suivante.",
        },
    ),
    ProofData(
        LORRAINE,
        "Concevoir",
        "nomenclature",
        ("AC11.03",),
        ("CE1.02", "CE1.03"),
        {
            "why": "L'atelier a câblé la carte à partir du dossier sans poser de question.",
            "how": "J'ai repris le schéma composant par composant et ajouté les références fournisseurs.",
            "mine": "",
        },
    ),
    ProofData(
        LORRAINE,
        "Vérifier",
        "banc",
        ("AC12.01", "AC12.02"),
        ("CE2.02",),
        {
            "why": "Les trois relevés respectent la procédure et le PV conclut sur chaque essai.",
            "how": "J'ai préparé le PV avant la séance, puis relevé dans l'ordre de la procédure.",
            "mine": "J'ai choisi seule le calibre de l'oscilloscope pour mesurer 41 mV.",
        },
    ),
    ProofData(
        NATHAN,
        "Concevoir",
        "schema-capteur",
        ("AC21.01",),
        ("CE1.01",),
        {
            "why": "La carte répond aux six exigences du cahier des charges, vérifiées en revue.",
            "how": "J'ai découpé la carte en blocs (alimentation, mesure, communication) avant de dessiner.",
            "mine": "J'ai conçu seul le schéma ; l'équipe a relu le routage.",
        },
    ),
    ProofData(
        NATHAN,
        "Concevoir",
        "choix-mcu",
        ("AC21.02",),
        ("CE1.02",),
        {
            "why": "Le choix repose sur des critères pondérés liés au cahier des charges, pas sur l'habitude.",
            "how": "Trois candidats, quatre critères, une note par critère, puis la décision en revue.",
            "mine": "J'ai construit seul le tableau et défendu le choix devant l'enseignante.",
        },
        submitted=True,
    ),
    ProofData(
        NATHAN,
        "Vérifier",
        "plan-tests",
        ("AC22.01",),
        ("CE2.02",),
        {
            "why": "Chaque exigence du cahier des charges est couverte par au moins un essai, jusque sur le terrain.",
            "how": "J'ai construit une matrice exigences × essais, puis rejoué les essais clés à la mise en service.",
            "mine": "J'ai écrit les essais de précision et d'autonomie, la matrice, et la fiche de mise en service.",
        },
        more_traces=("mise-en-service",),
        title="Vérifier la station, du plan de tests à la mise en service",
        submitted=True,
        review=(
            "demo.tp301",
            "validated",
            "La matrice couvre tout le cahier des charges, et la mise en service le confirme.",
        ),
    ),
    ProofData(
        NATHAN,
        "Vérifier",
        "courbe",
        ("AC22.02",),
        ("CE2.01",),
        {
            "why": "L'écart maximal de 0,4 °C reste sous la tolérance de 0,5 °C.",
            "how": "",
            "mine": "",
        },
    ),
    ProofData(
        NATHAN,
        "Implanter",
        "mise-en-service",
        ("AC24.01ESE", "AC24.02ESE"),
        analysis={
            "why": "La station a démarré du premier coup et les mesures remontent toutes les 5 minutes.",
            "how": "J'ai suivi la procédure pas à pas et coché chaque étape sur la fiche de mise en service.",
            "mine": "J'ai repéré seul une erreur de version du logiciel et refait le flashage.",
        },
        submitted=True,
        review=(
            "demo.sae302",
            "rework",
            "Joins la fiche de mise en service cochée : elle montre ta démarche pas à pas.",
        ),
    ),
    ProofData(
        EDOUARD,
        "Concevoir",
        "soudure",
        ("AC11.02",),
        analysis={"why": "La carte fonctionne du premier coup après les deux reprises.", "how": "", "mine": ""},
    ),
]


@dataclass(frozen=True)
class TaskData:
    """Tâche du carnet de suivi (Kanban et Gantt) d'un étudiant dans une SAÉ."""

    student: str
    sae: str
    title: str
    status: str  # todo, doing, done, abandoned
    start: date | None = None
    end: date | None = None
    done: date | None = None  # fin réelle : faite ou abandonnée le
    traces: tuple[str, ...] = ()  # clés de traces
    notes: str = ""
    started: date | None = None  # début réel
    baseline: tuple[date, date] | None = None  # planning initial, s'il diffère du prévu actuel
    added_later: bool = False  # ajoutée après le planning initial


# Nathan fige son planning initial de la SAÉ 3.01 au début de la SAÉ.
PLAN_FROZEN = (NATHAN, "sae301", datetime(2026, 9, 22, 18, 0))

TASKS = [
    TaskData(
        NATHAN,
        "sae301",
        "Schéma de la carte capteur",
        "done",
        date(2026, 9, 23),
        date(2026, 9, 30),
        date(2026, 9, 30),
        ("schema-capteur",),
        started=date(2026, 9, 23),
    ),
    TaskData(
        NATHAN,
        "sae301",
        "Choisir le microcontrôleur",
        "done",
        date(2026, 9, 30),
        date(2026, 10, 6),
        date(2026, 10, 6),
        ("choix-mcu",),
        started=date(2026, 10, 1),
    ),
    TaskData(
        NATHAN,
        "sae301",
        "Liaison LoRa vers la passerelle",
        "abandoned",
        date(2026, 10, 6),
        date(2026, 10, 13),
        date(2026, 10, 9),
        notes="Pas de passerelle LoRa disponible à l'IUT : on reste en Wi-Fi.",
        started=date(2026, 10, 7),
    ),
    TaskData(
        NATHAN,
        "sae301",
        "Écrire le plan de tests",
        "done",
        date(2026, 10, 13),
        date(2026, 10, 20),
        date(2026, 10, 23),  # trois jours de retard : le Gantt le montre
        ("plan-tests",),
        started=date(2026, 10, 12),
        baseline=(date(2026, 10, 13), date(2026, 10, 16)),  # replanifiée : une semaine de glissement
    ),
    TaskData(
        NATHAN,
        "sae301",
        "Valider la mesure sur 24 h",
        "doing",
        date(2026, 11, 30),
        date(2026, 12, 11),
        traces=("courbe",),
        started=date(2026, 12, 1),
        baseline=(date(2026, 11, 23), date(2026, 12, 4)),
    ),
    TaskData(
        NATHAN,
        "sae301",
        "Mesurer l'autonomie sur batterie",
        "todo",
        date(2026, 12, 14),
        date(2026, 12, 18),
        added_later=True,
    ),
    TaskData(NATHAN, "sae301", "Préparer la soutenance", "todo", date(2027, 1, 4), date(2027, 1, 15)),
]

# (étudiant, code d'AC, valeur, SAÉ ou None pour un positionnement global)
POSITIONINGS = [
    (FRANCK, "AC12.01", "acquired", "sae102"),
    (FRANCK, "AC12.02", "acquired", "sae102"),
    (FRANCK, "AC11.01", "in_progress", None),
    (LORRAINE, "AC11.03", "acquired", "sae101"),
    (LORRAINE, "AC12.01", "acquired", "sae102"),
    (NATHAN, "AC21.02", "acquired", "sae301"),
    (NATHAN, "AC22.02", "in_progress", "sae301"),
    (NATHAN, "AC24.02ESE", "acquired", "sae302"),
]


@dataclass(frozen=True)
class AssessmentData:
    student: str
    sae: str
    assessor: str
    publish: bool
    comment: str
    outcomes: tuple[tuple[str, str, str], ...]  # (AC, niveau, commentaire)
    criteria: tuple[tuple[str, str, str], ...] = ()  # (critère, niveau, commentaire)
    axes: tuple[tuple[str, tuple[str, ...]], ...] = ()  # (texte, AC)
    confirm_regression: bool = False
    decision: tuple[str, str, str] | None = None  # régression tranchée : (compte, maintenue/annulée, motif)
    published_on: date | None = None  # date de publication affichée (pas celle du chargement)


ASSESSMENTS = [
    AssessmentData(
        FRANCK,
        "sae102",
        "demo.sae102",
        True,
        "Bon travail de mesure ; le PV doit mieux conclure.",
        (
            ("AC12.01", "acquired", "Procédure suivie pas à pas, relevés complets."),
            ("AC12.02", "in_progress", "PV rempli, mais les conclusions restent trop brèves."),
        ),
        (
            ("approach", "acquired", ""),
            ("critical_review", "in_progress", "Repère l'erreur de calibre, sans en tirer de règle."),
        ),
        (
            ("Indiquer le calibre et la sonde utilisés pour chaque relevé.", ("AC12.01", "AC12.02")),
            ("Conclure chaque essai par « conforme » ou « non conforme », avec l'écart chiffré.", ("AC12.02",)),
        ),
        published_on=date(2026, 12, 4),
    ),
    AssessmentData(
        EDOUARD,
        "sae101",
        "demo.sae101",
        False,
        "",
        (
            ("AC11.01", "in_progress", "Besoin compris, contraintes pas encore chiffrées."),
            ("AC11.02", "acquired", "Carte fonctionnelle."),
        ),
    ),
    # Marcelle : AC12.01 validé, puis redescendu : la régression attend le responsable de « Vérifier ».
    AssessmentData(
        MARCELLE,
        "sae102",
        "demo.sae102",
        True,
        "Premier passage au banc.",
        (("AC12.01", "acquired", "Procédure appliquée sans erreur."),),
        axes=(("Préparer le PV avant la séance.", ("AC12.01",)),),
        published_on=date(2026, 11, 27),
    ),
    AssessmentData(
        MARCELLE,
        "sae102",
        "demo.sae102",
        True,
        "Second passage au banc.",
        (("AC12.01", "in_progress", "Mesures refaites sans suivre la procédure : relevés incohérents."),),
        axes=(
            ("Relire la procédure avant chaque mesure.", ("AC12.01",)),
            ("Vérifier la cohérence des relevés avant de quitter le banc.", ("AC12.01",)),
        ),
        confirm_regression=True,
        published_on=date(2026, 12, 9),
    ),
    AssessmentData(
        LORRAINE,
        "sae101",
        "demo.sae101",
        True,
        "Démarche de conception rigoureuse ; le dossier de fabrication est presque complet.",
        (
            ("AC11.01", "acquired", "Besoin analysé et contraintes chiffrées."),
            ("AC11.02", "acquired", "Dimensionnement justifié par le calcul."),
            ("AC11.03", "in_progress", "Il manque les consignes de contrôle après câblage."),
        ),
        (("approach", "acquired", ""),),
        (
            ("Ajouter au dossier les contrôles à faire après câblage.", ("AC11.03",)),
            ("Relier chaque choix du dossier à une exigence du cahier des charges.", ("AC11.01", "AC11.02", "AC11.03")),
        ),
        published_on=date(2026, 11, 6),
    ),
    # Nathan (BUT2) : AC22.01 acquis en octobre, redescendu en décembre ; le responsable de « Vérifier »
    # annule la régression : le niveau validé reste.
    AssessmentData(
        NATHAN,
        "sae301",
        "demo.sae301",
        True,
        "Revue de conception et plan de tests.",
        (
            ("AC21.01", "in_progress", "Solution correcte, alternatives peu explorées."),
            ("AC22.01", "acquired", "Plan de tests complet, matrice exigences × essais."),
        ),
        axes=(
            ("Comparer au moins deux solutions avant de choisir.", ("AC21.01",)),
            ("Garder une trace des solutions écartées et de la raison.", ("AC21.01", "AC22.01")),
        ),
        published_on=date(2026, 10, 23),
    ),
    AssessmentData(
        NATHAN,
        "sae301",
        "demo.sae301",
        True,
        "Validation finale de la station.",
        (
            ("AC21.01", "acquired", "Choix comparés et justifiés."),
            ("AC21.02", "acquired", "Comparatif pondéré convaincant."),
            ("AC22.01", "in_progress", "Les essais de reprise après coupure n'ont pas été faits."),
            ("AC22.02", "in_progress", "Validation sur 24 h réussie, conclusion du PV à compléter."),
        ),
        axes=(
            ("Conclure le PV par une décision de conformité.", ("AC22.01", "AC22.02")),
            ("Faire tous les essais du plan avant la validation finale.", ("AC22.01", "AC22.02")),
            ("Présenter les choix techniques avec leurs limites.", ("AC21.01", "AC21.02")),
        ),
        confirm_regression=True,
        decision=(
            "demo.verifier",
            "overruled",
            "Les essais manquants relèvent d'un incident de banc, pas d'une compétence perdue : "
            "le niveau acquis en octobre reste valable.",
        ),
        published_on=date(2026, 12, 4),
    ),
    AssessmentData(
        NATHAN,
        "sae302",
        "demo.sae302",
        True,
        "Mise en service exemplaire.",
        (
            ("AC24.01ESE", "acquired", "Procédure suivie et tracée."),
            ("AC24.02ESE", "exceeded", "A détecté et corrigé seul une erreur de version."),
        ),
        axes=(("Rédiger la fiche de mise en service pour un autre technicien.", ("AC24.01ESE",)),),
        published_on=date(2026, 11, 27),
    ),
]

# --- Portfolio entreprise et savoir-être (G9) ------------------------------------------------

# Grille de savoir-être du département, tenue par la directrice : (nom, description), dans l'ordre.
SOFT_SKILLS = [
    ("Travail en équipe", "Coopérer, répartir le travail, tenir ses engagements envers l'équipe."),
    ("Rigueur", "Vérifier, tracer et documenter ce que l'on fait."),
    ("Autonomie", "Avancer seul, chercher l'information, décider à son niveau."),
    ("Communication", "Expliquer et défendre un choix technique, à l'oral comme à l'écrit."),
]

# Étiquettes posées par les étudiants sur leurs traces : (clé de la trace, savoir-être).
SOFT_SKILL_TAGS = [
    ("plan-tests", ("Rigueur",)),
    ("courbe", ("Rigueur", "Autonomie")),
    ("choix-mcu", ("Communication",)),
    ("mise-en-service", ("Autonomie",)),
    ("proto", ("Travail en équipe",)),
    ("dissipateur", ("Travail en équipe", "Communication")),
]


@dataclass(frozen=True)
class ShowcaseData:
    """Un élément du portfolio entreprise : une preuve validée (son titre) ou, avec un savoir-être, une trace (sa clé)."""

    source: str
    title: str
    text: str
    soft_skill: str = ""
    show_files: bool = True


PRESENTATION = (
    NATHAN,
    "Candidature en alternance : technicien d'essais",
    "Étudiant en 2e année de BUT GEII, parcours électronique et systèmes embarqués. Je cherche une alternance "
    "en essais et validation de systèmes électroniques pour la rentrée 2027.",
)
SHOWCASE = [
    ShowcaseData(
        "Vérifier la station, du plan de tests à la mise en service",
        "Valider un système de mesure, du plan de tests à la mise en service",
        "Pour une station météo, j'ai relié chaque exigence du cahier des charges à un essai, puis rejoué les "
        "essais clés lors de la mise en service chez l'utilisateur.",
    ),
    ShowcaseData(
        "courbe",
        "Mener une validation sur 24 heures",
        "J'ai organisé seul l'acquisition sur une journée complète et comparé les mesures à une sonde de "
        "référence : écart maximal de 0,4 °C pour une tolérance de 0,5 °C.",
        soft_skill="Rigueur",
    ),
    ShowcaseData(
        "plan-tests",
        "Écrire un plan de tests qui couvre tout le cahier des charges",
        "Une matrice exigences × essais, tenue à jour à chaque version.",
        soft_skill="Rigueur",
        show_files=False,
    ),
    ShowcaseData(
        "mise-en-service",
        "Diagnostiquer seul une erreur de version",
        "Lors de la mise en service, j'ai détecté que la carte n'avait pas la bonne version du logiciel, "
        "trouvé la cause et corrigé la procédure.",
        soft_skill="Autonomie",
    ),
    ShowcaseData(
        "choix-mcu",
        "Défendre un choix technique en revue",
        "J'ai présenté un comparatif pondéré de trois microcontrôleurs et répondu aux objections de l'équipe.",
        soft_skill="Communication",
    ),
]


@dataclass(frozen=True)
class FinalData:
    """Une demande de PAÉ final, faite par la direction, et le brouillon qu'un étudiant a commencé."""

    semester: int
    title: str
    competences: tuple[int, ...]  # numéros : la compétence de ce numéro dans chaque parcours
    weeks: int  # échéance : tant de semaines après le chargement de la démo, à 23 h 59
    templates: str
    instructions: str
    student: str
    competence: str  # nom court de la partie que l'étudiant a commencée
    proof: str  # titre de la preuve validée insérée
    criteria: tuple[tuple[str, str], ...]


FINAL = FinalData(
    semester=3,
    title="PAÉ final du S3",
    competences=(1, 2, 4),
    weeks=4,
    templates="choice",
    instructions="Une partie par compétence de votre parcours. Appuyez chaque critère sur vos preuves validées.",
    student=NATHAN,
    competence="Vérifier",
    proof="Vérifier la station, du plan de tests à la mise en service",
    criteria=(
        (
            "result",
            "La station est validée : chaque exigence du cahier des charges est couverte par un essai, et la "
            "validation sur 24 h reste dans la tolérance de 0,5 °C.",
        ),
        (
            "approach",
            "J'ai d'abord écrit le plan de tests, puis mené les essais en atelier, enfin rejoué les essais clés "
            "lors de la mise en service.",
        ),
    ),
)
