"""Règles d'écriture du portfolio entreprise : l'étudiant compose les siens ; les autres lecteurs ne font que lire."""

from __future__ import annotations

from typing import Any

import rules

from apps.authz.rules import is_director_of
from apps.core.models import User


@rules.predicate
def is_its_student(user: User, presentation: Any) -> bool:
    return presentation is not None and presentation.student_id == user.pk and bool(user.is_student)


rules.add_perm("presentation.add_presentationportfolio", is_its_student)
rules.add_perm("presentation.change_presentationportfolio", is_its_student)
rules.add_perm("presentation.delete_presentationportfolio", is_its_student)
rules.add_perm("presentation.add_softskill", is_director_of)
rules.add_perm("presentation.change_softskill", is_director_of)
