"""Vue jury d'un PAÉ final : la même matière que la trame de l'étudiant, présentée AC par AC.

Elle se calcule sur les parties sérialisées, celles de l'instantané d'une remise comme celles d'un document
en cours : l'écran et les exports passent par le même code. Elle ne copie rien : les blocs sont désignés par
leur identifiant et les AC par leur code (décision ``2026-12-12-j4-03-vue-jury-et-exports-decoupage``).
"""

from __future__ import annotations

from typing import Any

from .models import FinalBlock

CRITERIA = [value for value, _ in FinalBlock.Criterion.choices]


def jury_view(part: dict[str, Any]) -> dict[str, Any]:
    """Preuves numérotées, AC et preuves qui les couvrent, 5 critères dans l'ordre du PN, compléments."""
    blocks = part.get("blocks") or []
    proofs = [b for b in blocks if b.get("kind") == FinalBlock.Kind.PROOF and b.get("proof")]
    outcomes = [
        {"code": o["code"], "proofs": [b["id"] for b in proofs if o["code"] in (b["proof"].get("outcomes") or [])]}
        for o in part.get("outcomes") or []
    ]
    answers = {b["criterion"]: b["id"] for b in blocks if b.get("kind") == FinalBlock.Kind.CRITERION}
    return {
        "proofs": [b["id"] for b in proofs],
        "outcomes": outcomes,
        "covered": sum(1 for o in outcomes if o["proofs"]),
        "criteria": [{"criterion": c, "block": answers.get(c)} for c in CRITERIA],
        "complements": [
            b["id"] for b in blocks if b.get("kind") not in (FinalBlock.Kind.PROOF, FinalBlock.Kind.CRITERION)
        ],
    }


def is_block_snapshot(snapshot: dict[str, Any]) -> bool:
    """Un instantané en blocs (J4-02 et après) ; ceux d'avant n'ont qu'un texte par partie."""
    parts = snapshot.get("parts")
    return isinstance(parts, list) and all(
        isinstance(p, dict) and isinstance(p.get("blocks"), list) and "outcomes" in p for p in parts
    )
