"""Export du portfolio entreprise : document autonome en HTML, Markdown ou PDF, pour un recruteur.

La matière est celle que sérialise ``PresentationSerializer`` ; on n'exporte que ce qu'un recruteur doit lire :
ni code d'AC, ni SAÉ, ni commentaire de l'équipe, ni élément dont la preuve n'est plus validée,
ni trace qui ne porte plus le savoir-être sous lequel elle est montrée.
"""

from __future__ import annotations

import re
from typing import Any

from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.text import slugify

from apps.pae.pdf import Asset, html_to_pdf
from apps.traces.models import StoredFile
from apps.traces.services.storage import protected_storage

from .models import Template

FORMATS = {
    "html": ("html", "text/html; charset=utf-8", "html"),
    "markdown": ("md", "text/markdown; charset=utf-8", "md"),
    "pdf": ("html", "application/pdf", "pdf"),
}
# Gabarit et début du nom de fichier par modèle de sortie (spécification G8).
TEMPLATES = {
    Template.DOCUMENT: ("presentation/export", "portfolio-entreprise"),
    Template.PROFILE: ("presentation/profile", "profil-de-competences"),
}


def _exported(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Compétences et leurs éléments exportables (preuve toujours validée)."""
    groups = []
    for group in data["competences"]:
        items = [item for item in group["items"] if item["validated"]]
        if items:
            groups.append({"competence": group["competence"], "items": items})
    return groups


def _shown_soft_skills(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Savoir-être et leurs éléments montrés (trace existante, étiquette toujours posée)."""
    groups = []
    for group in data.get("soft_skills", []):
        items = [item for item in group["items"] if item["shown"]]
        if items:
            groups.append({"soft_skill": group["soft_skill"], "items": items})
    return groups


def _image(file: dict[str, Any]) -> bool:
    return str(file["mime"]).startswith("image/")


def _assets(stored: dict[str, StoredFile]) -> list[Asset]:
    storage = protected_storage()
    assets = []
    for sha, file in stored.items():
        with storage.open(file.storage_key) as handle:
            assets.append((f"{sha}.{file.extension}", handle.read(), file.mime))
    return assets


def _item(item: dict[str, Any], stored: dict[str, StoredFile]) -> dict[str, Any]:
    files = item["files"]
    images = [
        {"src": f"{f['sha256']}.{stored[f['sha256']].extension}", "caption": f["caption"]}
        for f in files
        if _image(f) and f["sha256"] in stored
    ]
    others = [f["caption"] or "fichier joint" for f in files if not _image(f)]
    return {"title": item["title"], "text": item["text"].strip(), "images": images, "others": others}


def presentation_document(data: dict[str, Any], stored: dict[str, StoredFile]) -> dict[str, Any]:
    student = data["student"]
    competences = [
        {
            "name": group["competence"]["name"] or group["competence"]["short_name"],
            "items": [_item(item, stored) for item in group["items"]],
        }
        for group in _exported(data)
    ]
    soft_skills = [
        {
            "name": group["soft_skill"]["name"],
            "description": (group["soft_skill"].get("description") or "").strip(),
            "items": [_item(item, stored) for item in group["items"]],
        }
        for group in _shown_soft_skills(data)
    ]
    return {
        "title": data["title"],
        "student": f"{student['first_name']} {student['last_name']}".strip(),
        "intro": (data.get("intro") or "").strip(),
        "competences": competences,
        "soft_skills": soft_skills,
        "exported_on": timezone.localdate().strftime("%d/%m/%Y"),
    }


def profile_document(data: dict[str, Any]) -> dict[str, Any]:
    """Profil de compétences : par compétence puis par savoir-être, les titres seuls ; ni texte, ni fichier."""
    student = data["student"]
    return {
        "title": data["title"],
        "student": f"{student['first_name']} {student['last_name']}".strip(),
        "intro": (data.get("intro") or "").strip(),
        "competences": [
            {
                "name": group["competence"]["name"] or group["competence"]["short_name"],
                "titles": [item["title"] for item in group["items"]],
            }
            for group in _exported(data)
        ],
        "soft_skills": [
            {"name": group["soft_skill"]["name"], "titles": [item["title"] for item in group["items"]]}
            for group in _shown_soft_skills(data)
        ],
        "exported_on": timezone.localdate().strftime("%d/%m/%Y"),
    }


def render_presentation(
    data: dict[str, Any], kind: str, template: str = Template.DOCUMENT
) -> tuple[str | bytes, str, str]:
    """(contenu, type MIME, nom de fichier). Lève ``PdfUnavailable`` si le PDF ne peut pas être produit."""
    suffix, content_type, extension = FORMATS[kind]
    base, prefix = TEMPLATES[Template(template)]
    pdf = kind == "pdf"
    stored: dict[str, StoredFile] = {}
    if template == Template.PROFILE:
        document = profile_document(data)
    else:
        groups = [*_exported(data), *_shown_soft_skills(data)]
        shas = {f["sha256"] for g in groups for i in g["items"] for f in i["files"] if _image(f)}
        stored = {s.sha256: s for s in StoredFile.objects.filter(sha256__in=shas)}
        document = presentation_document(data, stored)
    content = str(render_to_string(f"{base}.{suffix}", {"doc": document, "with_images": pdf}))
    if kind == "markdown":
        content = re.sub(r"\n{3,}", "\n\n", content).strip() + "\n"
    filename = f"{slugify(f'{prefix}-{document["student"]}') or prefix}.{extension}"
    if pdf:
        return html_to_pdf(content, _assets(stored)), content_type, filename
    return content, content_type, filename
