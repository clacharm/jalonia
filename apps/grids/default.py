"""Grille livrée avec Jalonia : la grille « multi-SAÉ » (5 critères transversaux, 4 dimensions de lecture des AC).

Créée pour chaque département à la première consultation des grilles, en version 1 publiée. Le directeur la fait
évoluer par de nouvelles versions ; les enseignants la copient ou en dérivent une grille pour leur SAÉ.
Les clés des critères reprennent celles des critères transversaux de l'évaluation (``CriterionAssessment``).
"""

from __future__ import annotations

from typing import Any

TITLE = "Grille multi-SAÉ"
DESCRIPTION = (
    "Grille par défaut du département : cinq critères transversaux, évalués à titre formatif, et quatre dimensions "
    "pour lire chaque AC de la SAÉ. On évalue toujours sur quatre niveaux, mais « acquis » n'exige pas la même chose "
    "en BUT1 et en BUT3."
)
NOTE = "Version livrée avec Jalonia."


def _levels(nacq: str, in_progress: str, acquired: str, exceeded: str) -> dict[str, str]:
    return {"nacq": nacq, "in_progress": in_progress, "acquired": acquired, "exceeded": exceeded}


def _expected(level_1: str, level_2: str, level_3: str) -> dict[str, str]:
    return {"level_1": level_1, "level_2": level_2, "level_3": level_3}


def _criterion(key: str, label: str, question: str, descriptors: dict[str, str], expected: dict[str, str]) -> Any:
    return {
        "key": key,
        "label": label,
        "question": question,
        "block": "transversal",
        "mode": "levels",
        "descriptors": descriptors,
        "scale": None,
        "expected": expected,
    }


CONTENT: dict[str, Any] = {
    "criteria": [
        _criterion(
            "result",
            "Résultat",
            "Ce qui a été produit répond-il à l'attendu ?",
            _levels(
                "Aucun livrable exploitable, ou un livrable qui ne répond pas au besoin sur un point bloquant.",
                "Livrable partiel, ou conforme seulement sur une partie des exigences. Les écarts ne sont pas "
                "identifiés.",
                "Livrable conforme aux exigences de la SAÉ. Les écarts restants sont identifiés et expliqués.",
                "Livrable conforme et amélioré sur un point mesurable (performance, coût, fiabilité, lisibilité), "
                "avec l'argument à l'appui.",
            ),
            _expected(
                "Conforme à un cahier des charges fourni et précis.",
                "Conforme à un besoin à préciser soi-même en partie.",
                "Conforme à un besoin à négocier, contraintes qualité, coûts et réglementation comprises.",
            ),
        ),
        _criterion(
            "approach",
            "Démarche",
            "Comment l'étudiant a-t-il procédé ?",
            _levels(
                "Démarche absente ou impossible à reconstituer. Tâtonnement sans méthode.",
                "Démarche en partie suivie. Des étapes sont sautées ou inversées, et l'étudiant ne sait pas "
                "toujours dire où il en est.",
                "Démarche méthodique et traçable (étapes, ordre, vérifications intermédiaires), adaptée au niveau.",
                "Démarche organisée et anticipée (planification, points de contrôle, gestion des risques), "
                "réutilisable par d'autres.",
            ),
            _expected(
                "Suit une méthode ou une procédure fournie.",
                "Choisit une méthode parmi plusieurs et l'organise.",
                "Construit la démarche et la fait suivre à d'autres.",
            ),
        ),
        _criterion(
            "justification",
            "Justification",
            "Pourquoi ces choix ?",
            _levels(
                "Aucun choix n'est justifié, ou les justifications sont fausses.",
                "Choix décrits (« j'ai pris X ») mais peu ou mal justifiés : pas de lien avec une exigence, un "
                "calcul ou une mesure.",
                "Les choix principaux sont reliés à une exigence, un calcul, une mesure, une norme ou une CE. Au "
                "moins une option écartée est citée.",
                "Choix comparés selon des critères explicites (tableau de choix, compromis chiffré), avec une "
                "référence externe pertinente.",
            ),
            _expected(
                "Relie un choix à une exigence ou à un calcul.",
                "Compare au moins deux options.",
                "Argumente un compromis, risques et coûts compris.",
            ),
        ),
        _criterion(
            "critical_review",
            "Retour critique",
            "Quelles limites, quelles améliorations ?",
            _levels(
                "Aucun regard critique, ou une auto-évaluation sans rapport avec le travail (« tout a marché »).",
                "Les limites sont citées, mais restent générales ou ne remontent pas aux causes.",
                "Les limites et les erreurs sont analysées jusqu'à une cause plausible, avec une amélioration "
                "concrète proposée.",
                "Analyse jusqu'à la cause racine, action corrective et préventive, moyen de vérification. "
                "L'étudiant relie l'erreur à sa pratique future.",
            ),
            _expected(
                "Repère une erreur et en propose une cause.",
                "Remonte à la cause et propose une correction.",
                "Propose des actions préventives et en vérifie l'effet.",
            ),
        ),
        _criterion(
            "adaptability",
            "Capacité d'adaptation",
            "Face à un imprévu, ou dans une autre situation ?",
            _levels(
                "Bloqué devant l'imprévu, sans réaction ni demande d'aide utile.",
                "Réagit à l'imprévu avec une aide importante, ou ne transpose pas à une situation voisine.",
                "Adapte sa démarche à un imprévu, ou explique ce qu'il changerait dans une situation voisine "
                "proposée à l'oral.",
                "Transpose spontanément à une autre situation (autre SAÉ, stage, projet personnel) et anticipe les "
                "adaptations.",
            ),
            _expected(
                "Réagit à un imprévu avec une aide ponctuelle.",
                "Réagit seul, explique la transposition.",
                "Anticipe les imprévus et transpose d'un contexte à l'autre.",
            ),
        ),
    ],
    "dimensions": [
        {
            "key": "production",
            "label": "Production",
            "question": "Ce que l'étudiant a fait pour l'AC.",
            "descriptors": _levels(
                "Absente, inexploitable, ou non conforme sur un point bloquant.",
                "Partielle, ou conforme seulement avec une aide importante.",
                "Conforme aux exigences de la SAÉ.",
                "Conforme et améliorée sur un point mesurable.",
            ),
        },
        {
            "key": "autonomy",
            "label": "Autonomie",
            "question": "L'aide reçue, comparée à l'attendu du niveau.",
            "descriptors": _levels(
                "Ne progresse pas, même avec de l'aide.",
                "Aide plus importante que l'attendu du niveau.",
                "Autonomie attendue au niveau.",
                "Autonomie supérieure à l'attendu.",
            ),
        },
        {
            "key": "explanation",
            "label": "Explication",
            "question": "À l'oral ou dans la preuve.",
            "descriptors": _levels(
                "Ne sait pas décrire ce qu'il a fait.",
                "Décrit le « quoi » sans le « pourquoi ».",
                "Explique le « pourquoi » et le « comment » ; repère et corrige ses erreurs.",
                "Explique aussi les options écartées et les limites de validité.",
            ),
        },
        {
            "key": "evidence",
            "label": "Preuve",
            "question": "Les traces de la SAÉ dans le PAÉ.",
            "descriptors": _levels(
                "Aucune trace attribuable à l'étudiant.",
                "Trace présente, mais sa part du travail ou le lien avec l'AC reste flou.",
                "Au moins une preuve complète (contextualisée, analyse « prouver », AC cité).",
                "Preuve complète qui cite une CE et la relie à une mesure ou à un critère.",
            ),
        },
    ],
    "observables": [],
}
