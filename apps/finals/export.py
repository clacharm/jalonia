"""Export du PAÉ final : document autonome en HTML, Markdown ou PDF, en trame de l'étudiant ou en vue jury.

La matière est celle que montre l'écran : les parties sérialisées par ``FinalPortfolioSerializer`` (l'instantané
pour un document remis, l'état actuel sinon) et la vue jury qu'elles portent. Elle est mise à plat une fois
dans un dictionnaire, puis mise en forme par un gabarit (décision ``2026-12-12-j4-03-vue-jury-et-exports-decoupage``).
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any

from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.text import slugify

from apps.pae.export import PROVE_LABELS
from apps.pae.models import Level, Proof
from apps.pae.pdf import Asset, html_to_pdf
from apps.traces.models import StoredFile
from apps.traces.services.storage import protected_storage

from .grading import number
from .models import FinalAssessment, FinalBlock, Template

FORMATS = {
    "html": ("finals/export.html", "text/html; charset=utf-8", "html"),
    "markdown": ("finals/export.md", "text/markdown; charset=utf-8", "md"),
    "pdf": ("finals/export.html", "application/pdf", "pdf"),
}
VIEWS = {"template": "Trame de l'étudiant", "jury": "Vue jury"}
CRITERION_LABELS = dict(FinalBlock.Criterion.choices)


def _day(value: str | None) -> str:
    moment = parse_datetime(value) if value else None
    return timezone.localtime(moment).strftime("%d/%m/%Y") if moment else ""


def _shas(data: dict[str, Any]) -> Iterator[str]:
    """Empreintes des images que le document montre : images des blocs, des traces et des preuves."""
    for part in data["parts"]:
        for block in part["blocks"]:
            if block.get("image"):
                yield block["image"]["sha256"]
            traces = [block["trace"]] if block.get("trace") else []
            traces += (block.get("proof") or {}).get("traces") or []
            for trace in traces:
                yield from (f["sha256"] for f in trace.get("files") or [] if f["mime"].startswith("image/"))


class _Images:
    """Nom sous lequel chaque image est jointe à la conversion PDF, et son contenu ; une seule fois chacune."""

    def __init__(self, data: dict[str, Any]) -> None:
        self.stored = {s.sha256: s for s in StoredFile.objects.filter(sha256__in=set(_shas(data)))}

    def src(self, sha: str) -> str:
        stored = self.stored.get(sha)
        return f"{sha}.{stored.extension}" if stored else ""

    def assets(self) -> list[Asset]:
        storage = protected_storage()
        assets = []
        for sha, stored in self.stored.items():
            with storage.open(stored.storage_key) as handle:
                assets.append((self.src(sha), handle.read(), stored.mime))
        return assets


def _trace(trace: dict[str, Any], images: _Images) -> dict[str, Any]:
    files = trace.get("files") or []
    named = [(f, f["caption"] or f"fichier {i}") for i, f in enumerate(files, start=1)]
    return {
        "title": trace["title"],
        "situation": trace["situation"],
        "date": _day(trace.get("captured_at")),
        "body": (trace.get("body") or "").strip(),
        "url": trace.get("url") or "",
        "files": [name for _, name in named],
        "images": [
            {"src": images.src(f["sha256"]), "caption": name} for f, name in named if f["mime"].startswith("image/")
        ],
        "documents": [name for f, name in named if not f["mime"].startswith("image/")],
    }


def _block(block: dict[str, Any], images: _Images) -> dict[str, Any]:
    proof = block.get("proof")
    image = block.get("image")
    return {
        "kind": block["kind"],
        "text": block.get("text") or "",
        "caption": block.get("caption") or "",
        "criterion": CRITERION_LABELS.get(block.get("criterion") or "", ""),
        "proof": proof
        and {
            "title": proof["title"],
            "state": Proof.State(proof["state"]).label.lower(),
            "outcomes": proof.get("outcomes") or [],
            "analysis": [
                (label, ((proof.get("analysis") or {}).get(k) or "").strip()) for k, label in PROVE_LABELS.items()
            ],
            "traces": [_trace(t, images) for t in proof.get("traces") or []],
        },
        "trace": _trace(block["trace"], images) if block.get("trace") else None,
        "missing_trace": block["kind"] == FinalBlock.Kind.TRACE and not block.get("trace"),
        "image": image and {"src": images.src(image["sha256"]), "caption": block.get("caption") or "image"},
    }


def _assessment(assessment: dict[str, Any] | None, rule: dict[str, Any] | None) -> dict[str, Any] | None:
    """Évaluation publiée du jury, mise à plat ; un brouillon n'est jamais exporté."""
    if not assessment or not assessment.get("published_at"):
        return None
    grade = assessment.get("grade")
    grade_text = ""
    if grade is not None:
        grade_text = number(grade)
        if rule:
            grade_text += f"/{rule['scale']} (coefficient {number(rule['coefficient'])})"
    author = assessment.get("published_by") or {}
    return {
        "decision": dict(FinalAssessment.Decision.choices).get(assessment.get("decision") or "", ""),
        "grade": grade_text,
        "criteria": [
            {"label": CRITERION_LABELS[c["criterion"]], "level": Level(c["level"]).label, "axes": c.get("axes") or []}
            for c in assessment.get("criteria") or []
        ],
        "text": assessment.get("text") or "",
        "published_on": _day(assessment["published_at"]),
        "published_by": f"{author.get('first_name', '')} {author.get('last_name', '')}".strip(),
    }


def _part(part: dict[str, Any], images: _Images, rule: dict[str, Any] | None = None) -> dict[str, Any]:
    blocks = {b["id"]: _block(b, images) for b in part["blocks"]}
    jury = part["jury"]
    rank = {block_id: n for n, block_id in enumerate(jury["proofs"], start=1)}
    covering = {o["code"]: o["proofs"] for o in jury["outcomes"]}
    competence = part["competence"]
    return {
        "heading": f"Compétence {competence['number']} : {competence['short_name']}",
        "name": competence["name"],
        "outcomes": [
            {
                "code": o["code"],
                "text": o["text"],
                "current": Level(o["current"]).label if o["current"] else "",
                "proofs": ", ".join(f"P{rank[b]}" for b in covering.get(o["code"], []) if b in rank),
            }
            for o in part["outcomes"]
        ],
        "covered": jury["covered"],
        "blocks": [blocks[b["id"]] for b in part["blocks"]],
        "proofs": [(rank[b], blocks[b]) for b in jury["proofs"]],
        "criteria": [
            {"label": CRITERION_LABELS[c["criterion"]], "text": blocks[c["block"]]["text"] if c["block"] else None}
            for c in jury["criteria"]
        ],
        "complements": [blocks[b] for b in jury["complements"]],
        "answered": sum(1 for c in jury["criteria"] if c["block"]),
        "assessment": _assessment(part.get("assessment"), rule),
    }


def final_document(data: dict[str, Any], view: str, images: _Images) -> dict[str, Any]:
    """Tout ce que montre le PAÉ final dans la présentation demandée, prêt à mettre en forme."""
    student = data["student"]
    submitted = data["state"] == "submitted"
    return {
        "title": data["request"]["title"],
        "student": f"{student['first_name']} {student['last_name']}".strip(),
        "state": f"Remis le {_day(data['submitted_at'])}"
        if submitted
        else f"En cours, à remettre avant le {_day(data['deadline'])}",
        "snapshot_on": _day(data.get("snapshot_at")) if data.get("read_from") == "snapshot" else "",
        "template": Template(data["template"]).label,
        "free": data["template"] == Template.FREE,
        "view": view,
        "view_label": VIEWS[view],
        "exported_on": timezone.localtime().strftime("%d/%m/%Y"),
        "instructions": data["request"].get("instructions") or "",
        "parts": [_part(p, images, data.get("grade_rule")) for p in data["parts"]],
    }


def render_final(data: dict[str, Any], kind: str, view: str) -> tuple[str | bytes, str, str]:
    """(contenu, type MIME, nom de fichier) du PAÉ final sérialisé ``data``, au format et dans la présentation donnés.

    Lève ``PdfUnavailable`` si le PDF ne peut pas être produit.
    """
    template, content_type, extension = FORMATS[kind]
    images = _Images(data)
    document = final_document(data, view, images)
    pdf = kind == "pdf"
    content = str(render_to_string(template, {"doc": document, "with_images": pdf}))
    if kind == "markdown":
        content = re.sub(r"\n{3,}", "\n\n", content).strip() + "\n"
    prefix = "pae-final-jury" if view == "jury" else "pae-final"
    name = slugify(f"{prefix}-{document['student']}") or "pae-final"
    filename = f"{name}.{extension}"
    if pdf:
        return html_to_pdf(content, images.assets()), content_type, filename
    return content, content_type, filename
