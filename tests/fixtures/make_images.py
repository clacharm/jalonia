"""Images de test générées à la volée : aucune photo réelle, métadonnées factices."""

from __future__ import annotations

import io

import pillow_heif
from PIL import ExifTags, Image

pillow_heif.register_heif_opener()

# Coordonnées factices (océan Atlantique), jamais une position réelle d'un étudiant.
FAKE_GPS = {
    ExifTags.GPS.GPSLatitudeRef: "N",
    ExifTags.GPS.GPSLatitude: (10.0, 0.0, 0.0),
    ExifTags.GPS.GPSLongitudeRef: "W",
    ExifTags.GPS.GPSLongitude: (30.0, 0.0, 0.0),
}


def _canvas(width: int, height: int, mode: str = "RGB") -> Image.Image:
    image = Image.new(mode, (width, height), (30, 58, 138) if mode == "RGB" else (30, 58, 138, 128))
    image.paste((240, 200, 40) if mode == "RGB" else (240, 200, 40, 255), (0, 0, width // 2, height // 3))
    return image


def jpeg_with_gps(width: int = 64, height: int = 32, orientation: int | None = None) -> bytes:
    exif = Image.Exif()
    exif[ExifTags.Base.Make] = "AppareilFactice"
    exif[ExifTags.Base.Model] = "Modele-Test"
    if orientation:
        exif[ExifTags.Base.Orientation] = orientation
    exif[ExifTags.IFD.GPSInfo] = FAKE_GPS
    out = io.BytesIO()
    _canvas(width, height).save(out, format="JPEG", exif=exif)
    return out.getvalue()


def png_rgba(width: int = 40, height: int = 40) -> bytes:
    out = io.BytesIO()
    _canvas(width, height, "RGBA").save(out, format="PNG")
    return out.getvalue()


def webp(width: int = 40, height: int = 40) -> bytes:
    out = io.BytesIO()
    _canvas(width, height).save(out, format="WEBP")
    return out.getvalue()


def heic(width: int = 64, height: int = 48) -> bytes:
    out = io.BytesIO()
    _canvas(width, height).save(out, format="HEIF")
    return out.getvalue()


def huge_png_header(width: int = 20_000, height: int = 20_000) -> bytes:
    """PNG valide aux dimensions démesurées (400 Mpx) mais très léger : une « bombe de décompression »."""
    out = io.BytesIO()
    Image.new("1", (width, height)).save(out, format="PNG")
    return out.getvalue()


def large_png_header(width: int = 8_000, height: int = 8_000) -> bytes:
    """64 Mpx : sous le seuil de Pillow, mais au-dessus de la limite de Jalonia (50 Mpx)."""
    return huge_png_header(width, height)


EXECUTABLE = b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 56 + b"This program cannot be run in DOS mode."
PDF = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << /Root 1 0 R >>\n%%EOF\n"
