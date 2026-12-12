"""Règles d'écriture du PAÉ final : le directeur des études fait la demande et constitue les jurys ;
l'étudiant rédige le sien."""

from __future__ import annotations

from typing import Any

import rules

from apps.authz.rules import is_director_of
from apps.core.models import User


@rules.predicate
def is_its_student(user: User, final: Any) -> bool:
    return final is not None and final.student_id == user.pk


rules.add_perm("finals.add_finalrequest", is_director_of)
rules.add_perm("finals.change_finalrequest", is_director_of)
rules.add_perm("finals.delete_finalrequest", is_director_of)
rules.add_perm("finals.change_finalportfolio", is_its_student)
rules.add_perm("finals.add_jury", is_director_of)
rules.add_perm("finals.change_jury", is_director_of)
rules.add_perm("finals.delete_jury", is_director_of)
