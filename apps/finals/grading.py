"""Note du jury : réglage du département (``settings["jury_grade"]``), contrôles et avertissement d'incohérence.

Spécification E4 / E6 : note activable, barème et coefficient paramétrables ; avec une note minimale, une note
incohérente avec la décision déclenche un avertissement (non bloquant).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from apps.core.models import Department

DEFAULT: dict[str, Any] = {"enabled": False, "scale": 20, "coefficient": 1, "minimum": None}


def grade_setting(department: Department | None) -> dict[str, Any]:
    """Réglage du département, complété par les valeurs par défaut."""
    stored = (department.settings or {}).get("jury_grade", {}) if department else {}
    return {**DEFAULT, **{k: v for k, v in stored.items() if k in DEFAULT}}


def number(value: float | Decimal | None) -> str:
    """« 8,5 », « 10 » : écriture française, sans zéros inutiles."""
    if value is None:
        return ""
    text = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def incoherence(rule: dict[str, Any] | None, decision: str, grade: Decimal | float | None) -> str:
    """Avertissement si la note contredit la décision au regard de la note minimale ; vide sinon."""
    if not rule or rule.get("minimum") is None or grade is None or not decision:
        return ""
    minimum, scale = float(rule["minimum"]), rule["scale"]
    if decision == "A" and float(grade) < minimum:
        return f"Note et décision incohérentes : décision A avec une note inférieure à {number(minimum)}/{scale}."
    if decision == "NA" and float(grade) >= minimum:
        return f"Note et décision incohérentes : décision NA avec une note d'au moins {number(minimum)}/{scale}."
    return ""
