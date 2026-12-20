"""Réception d'un fichier : contrôle du type réel, normalisation, stockage par empreinte."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from typing import Any

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.db import transaction

from apps.core.models import User
from apps.traces.models import FileUpload, StoredFile

from .images import ImageRejected, normalize_image

IMAGE_KINDS = {"jpeg", "png", "webp", "heic"}
_DOCUMENTS = {"pdf": ("application/pdf", "pdf"), "text": ("text/plain", "txt")}
_HEIF_BRANDS = {b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1"}


class UploadRejected(ValueError):
    """Fichier refusé ; le message est destiné à l'utilisateur."""


def protected_storage() -> Any:
    return storages["protected"]


def sniff(data: bytes) -> str | None:
    """Type réel d'après la signature du contenu (jamais l'extension ni le type annoncé)."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data[4:8] == b"ftyp" and data[8:12] in _HEIF_BRANDS:
        return "heic"
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data and b"\x00" not in data:
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            return None
        return "text"
    return None


def _read_limited(chunks: Iterable[bytes]) -> bytes:
    limit = settings.JALONIA_MAX_UPLOAD_MB * 1024 * 1024
    parts, total = [], 0
    for chunk in chunks:
        total += len(chunk)
        if total > limit:
            raise UploadRejected(f"Fichier trop volumineux (maximum {settings.JALONIA_MAX_UPLOAD_MB} Mo).")
        parts.append(chunk)
    return b"".join(parts)


def store_upload(upload: Any, *, user: User, original_name: str = "") -> StoredFile:
    """Normalise et stocke un fichier envoyé, une seule fois par contenu."""
    data = _read_limited(upload.chunks())
    kind = sniff(data)
    if kind is None:
        raise UploadRejected("Type de fichier non accepté (images, PDF ou texte seulement).")

    width = height = None
    if kind in IMAGE_KINDS:
        try:
            image = normalize_image(data, kind)
        except ImageRejected as exc:
            raise UploadRejected(str(exc)) from exc
        data, mime, extension, width, height = image.data, image.mime, image.extension, image.width, image.height
    else:
        mime, extension = _DOCUMENTS[kind]

    sha = hashlib.sha256(data).hexdigest()
    key = f"{sha[:2]}/{sha[2:4]}/{sha}.{extension}"
    storage = protected_storage()
    with transaction.atomic():
        if not storage.exists(key):
            storage.save(key, ContentFile(data))
        stored, created = StoredFile.objects.get_or_create(
            sha256=sha,
            defaults={"size": len(data), "mime": mime, "storage_key": key, "width": width, "height": height},
        )
        name = original_name or getattr(upload, "name", "") or ""
        FileUpload.objects.create(stored_file=stored, user=user, original_name=name[:255])

    if created and stored.is_image:
        from apps.traces.tasks import make_thumbnails

        transaction.on_commit(lambda: make_thumbnails.enqueue(sha))
    return stored
