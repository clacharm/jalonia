"""Filtres des gabarits d'export Markdown."""

from __future__ import annotations

import re

from django import template

register = template.Library()

# Partout : ce qui met en forme ou crée un lien. En début de ligne : titres et listes
# (« > », qui ouvrirait une citation, est déjà neutralisé en entité).
_INLINE = re.compile(r"([\\`*_\[\]|~])")
_LINE_MARK = re.compile(r"^(\s*)([#+-])", re.MULTILINE)
_LINE_NUMBER = re.compile(r"^(\s*\d+)([.)])", re.MULTILINE)


@register.filter
def md(value: object) -> str:
    """Texte saisi par l'utilisateur, rendu inerte en Markdown : ni balise HTML, ni mise en forme."""
    text = str(value or "")
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = _INLINE.sub(r"\\\1", text)
    text = _LINE_MARK.sub(r"\1\\\2", text)
    return _LINE_NUMBER.sub(r"\1\\\2", text)


@register.filter
def md_block(value: object) -> str:
    """Comme ``md``, sur plusieurs lignes : chaque ligne reste un paragraphe du même bloc."""
    return "  \n".join(md(line) for line in str(value or "").splitlines())


@register.filter
def md_quote(value: object) -> str:
    """Citation Markdown : chaque ligne, rendue inerte, précédée de « > »."""
    return "\n".join(f"> {md(line)}" for line in str(value or "").splitlines())
