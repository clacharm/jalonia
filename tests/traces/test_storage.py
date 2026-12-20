"""Réception et stockage des fichiers."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from apps.traces.models import FileUpload, StoredFile, Thumbnail
from apps.traces.services.storage import UploadRejected, protected_storage, sniff, store_upload
from apps.traces.tasks import THUMBNAIL_SIZES, ensure_thumbnail, make_thumbnails
from tests.factories import StudentFactory
from tests.fixtures import make_images as img

pytestmark = [pytest.mark.django_db, pytest.mark.unit]


def stored_bytes(stored: StoredFile) -> bytes:
    with protected_storage().open(stored.storage_key, "rb") as fh:
        return fh.read()


def test_stockage_deduplique(upload):
    alice, bob = StudentFactory.create(), StudentFactory.create()
    first = store_upload(upload(img.jpeg_with_gps(), "IMG_0001.jpg"), user=alice)
    second = store_upload(upload(img.jpeg_with_gps(), "photo-equipe.jpg"), user=bob)
    assert first.pk == second.pk
    assert StoredFile.objects.count() == 1
    assert list(FileUpload.objects.order_by("id").values_list("original_name", flat=True)) == [
        "IMG_0001.jpg",
        "photo-equipe.jpg",
    ]
    assert first.storage_key == f"{first.pk[:2]}/{first.pk[2:4]}/{first.pk}.jpg"


@pytest.mark.security
def test_exif_gps_supprime(upload):
    source = Image.open(io.BytesIO(img.jpeg_with_gps()))
    assert source.getexif().get_ifd(0x8825)  # la source a bien un GPS factice
    stored = store_upload(upload(img.jpeg_with_gps()), user=StudentFactory.create())
    clean = Image.open(io.BytesIO(stored_bytes(stored)))
    assert dict(clean.getexif()) == {}
    assert "exif" not in clean.info and "icc_profile" not in clean.info
    assert b"AppareilFactice" not in stored_bytes(stored)


def test_orientation_appliquee(upload):
    # Orientation 6 = rotation de 90° : une image 64×32 doit ressortir en 32×64.
    stored = store_upload(upload(img.jpeg_with_gps(64, 32, orientation=6)), user=StudentFactory.create())
    assert (stored.width, stored.height) == (32, 64)


def test_heic_converti_en_jpeg(upload):
    stored = store_upload(upload(img.heic(), "IMG_1234.HEIC"), user=StudentFactory.create())
    assert stored.mime == "image/jpeg"
    assert stored.storage_key.endswith(".jpg")
    assert Image.open(io.BytesIO(stored_bytes(stored))).format == "JPEG"


@pytest.mark.parametrize(
    ("data", "mime"),
    [
        (img.png_rgba(), "image/png"),
        (img.webp(), "image/webp"),
        (img.PDF, "application/pdf"),
        ("Compte rendu de séance\n".encode(), "text/plain"),
    ],
)
def test_types_acceptes(upload, data, mime):
    assert store_upload(upload(data), user=StudentFactory.create()).mime == mime


def test_image_reduite(settings, upload):
    settings.JALONIA_IMAGE_MAX_SIDE = 50
    stored = store_upload(upload(img.jpeg_with_gps(200, 100)), user=StudentFactory.create())
    assert (stored.width, stored.height) == (50, 25)


@pytest.mark.security
@pytest.mark.parametrize("data", [img.EXECUTABLE, b"\x00\x01\x02binaire", b"\xff\xfe\xfd non utf-8", b""])
def test_type_reel_controle(upload, data):
    with pytest.raises(UploadRejected, match="non accepté"):
        store_upload(upload(data, "vacances.jpg"), user=StudentFactory.create())
    assert not StoredFile.objects.exists()


@pytest.mark.security
def test_image_corrompue_refusee(upload):
    with pytest.raises(UploadRejected, match="illisible"):
        store_upload(upload(b"\xff\xd8\xff" + b"pas une image"), user=StudentFactory.create())


@pytest.mark.security
def test_taille_maximale(settings, upload):
    settings.JALONIA_MAX_UPLOAD_MB = 1
    with pytest.raises(UploadRejected, match="trop volumineux"):
        store_upload(upload(b"a" * (1024 * 1024 + 1)), user=StudentFactory.create())


@pytest.mark.security
@pytest.mark.parametrize("make", [img.huge_png_header, img.large_png_header])
def test_bombe_decompression_refusee(upload, make):
    with pytest.raises(UploadRejected, match="démesurées"):
        store_upload(upload(make()), user=StudentFactory.create())


def test_signatures():
    assert sniff(img.heic()) == "heic"
    assert sniff(img.jpeg_with_gps()) == "jpeg"
    assert sniff(b"") is None


def test_vignettes_idempotentes(upload, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        stored = store_upload(upload(img.jpeg_with_gps(3000, 1500)), user=StudentFactory.create())
    assert set(Thumbnail.objects.values_list("size", flat=True)) == set(THUMBNAIL_SIZES)
    make_thumbnails.call(stored.pk)
    make_thumbnails.call(stored.pk)
    assert Thumbnail.objects.count() == len(THUMBNAIL_SIZES)
    thumb = ensure_thumbnail(stored, 320)
    with protected_storage().open(thumb.storage_key, "rb") as fh:
        assert max(Image.open(fh).size) == 320


def test_vignette_png_et_document_ignore(upload):
    png = store_upload(upload(img.png_rgba()), user=StudentFactory.create())
    assert ensure_thumbnail(png, 320).storage_key.endswith(".png")
    pdf = store_upload(upload(img.PDF), user=StudentFactory.create())
    make_thumbnails.call(pdf.pk)
    make_thumbnails.call("0" * 64)
    assert not Thumbnail.objects.filter(stored_file=pdf).exists()


def test_vignette_concurrente(upload, monkeypatch):
    stored = store_upload(upload(img.jpeg_with_gps()), user=StudentFactory.create())
    other = ensure_thumbnail(stored, 320)
    # Simule une autre exécution qui crée la vignette entre la vérification et l'insertion.
    calls = {"n": 0}
    real_filter = Thumbnail.objects.filter

    def first_none(*args, **kwargs):
        calls["n"] += 1
        return Thumbnail.objects.none() if calls["n"] == 1 else real_filter(*args, **kwargs)

    monkeypatch.setattr(Thumbnail.objects, "filter", first_none)
    assert ensure_thumbnail(stored, 320) == other


def test_libelles():
    stored = StoredFile(sha256="a" * 64, size=1, mime="image/png", storage_key="k.png")
    assert str(stored) == "aaaaaaaaaaaa (image/png)"
    assert str(Thumbnail(stored_file=stored, size=320)) == "aaaaaaaaaaaa · 320px"
    assert str(FileUpload(stored_file=stored, original_name="a.png")) == "a.png"
    assert str(FileUpload(stored_file=stored)) == "a" * 64


@pytest.mark.security
@pytest.mark.parametrize("keep", [300, 0.7])
def test_image_tronquee_refusee(upload, keep):
    # Coupée dans l'en-tête (échec à l'ouverture) ou dans les données (échec au décodage).
    out = io.BytesIO()
    Image.effect_noise((400, 300), 64).convert("RGB").save(out, format="JPEG")
    data = out.getvalue()
    cut = keep if isinstance(keep, int) else int(len(data) * keep)
    with pytest.raises(UploadRejected, match="illisible"):
        store_upload(upload(data[:cut]), user=StudentFactory.create())


@pytest.mark.parametrize(("mode", "fmt", "expected_mime"), [("CMYK", "JPEG", "image/jpeg"), ("P", "PNG", "image/png")])
def test_modes_de_couleur_convertis(upload, mode, fmt, expected_mime):
    out = io.BytesIO()
    Image.new(mode, (20, 20)).save(out, format=fmt)
    stored = store_upload(upload(out.getvalue()), user=StudentFactory.create())
    assert stored.mime == expected_mime
    assert Image.open(io.BytesIO(stored_bytes(stored))).mode in ("RGB", "RGBA")
