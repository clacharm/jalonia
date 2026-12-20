"""Normalisation des images : orientation appliquée, aucune métadonnée, taille bornée."""

from __future__ import annotations

import io
import warnings
from dataclasses import dataclass
from typing import Any

import pillow_heif
from django.conf import settings
from PIL import Image, ImageOps, UnidentifiedImageError

pillow_heif.register_heif_opener()


class ImageRejected(ValueError):
    """Image illisible, ou trop grande pour être décodée sans risque."""


@dataclass(frozen=True)
class NormalizedImage:
    data: bytes
    mime: str
    extension: str
    width: int
    height: int


# Format de sortie selon le format détecté : HEIC/HEIF devient JPEG.
_OUTPUT = {
    "jpeg": ("JPEG", "image/jpeg", "jpg"),
    "heic": ("JPEG", "image/jpeg", "jpg"),
    "png": ("PNG", "image/png", "png"),
    "webp": ("WEBP", "image/webp", "webp"),
}

_SAVE_OPTIONS: dict[str, dict[str, Any]] = {
    "JPEG": {"quality": 85, "optimize": True},
    "WEBP": {"quality": 85},
    "PNG": {"optimize": True},
}


def open_image(data: bytes) -> Image.Image:
    """Ouvre une image en refusant les « bombes de décompression » avant tout décodage."""
    try:
        image = Image.open(io.BytesIO(data))
    except Image.DecompressionBombError as exc:
        raise ImageRejected("Image aux dimensions démesurées.") from exc
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:  # tronquée, corrompue, en-tête invalide
        raise ImageRejected("Image illisible.") from exc
    width, height = image.size
    if width * height > settings.JALONIA_IMAGE_MAX_PIXELS:
        raise ImageRejected("Image aux dimensions démesurées.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        try:
            image.load()
        except (OSError, SyntaxError, Image.DecompressionBombWarning) as exc:
            raise ImageRejected("Image illisible.") from exc
    return image


def encode(image: Image.Image, fmt: str) -> bytes:
    """Réencode l'image sans aucune métadonnée (EXIF, XMP, ICC, texte)."""
    if fmt == "JPEG" and image.mode != "RGB":
        image = image.convert("RGB")
    elif image.mode not in ("RGB", "RGBA", "L", "LA"):
        image = image.convert("RGBA")
    image.info = {}
    out = io.BytesIO()
    options = _SAVE_OPTIONS[fmt]
    image.save(out, format=fmt, **options)
    return out.getvalue()


def normalize_image(data: bytes, kind: str) -> NormalizedImage:
    image = open_image(data)
    image = ImageOps.exif_transpose(image)  # applique l'orientation avant de jeter les EXIF
    side = settings.JALONIA_IMAGE_MAX_SIDE
    image.thumbnail((side, side))
    fmt, mime, extension = _OUTPUT[kind]
    return NormalizedImage(encode(image, fmt), mime, extension, image.width, image.height)
