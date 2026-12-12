"""Exports du PAÉ final : HTML, Markdown et PDF, en trame de l'étudiant ou en vue jury."""

from __future__ import annotations

from datetime import timedelta

import httpx
import pytest
import respx
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.authz.roles import Role
from apps.finals.models import FinalRequest
from apps.pae.models import Proof
from apps.traces.models import TraceFile
from apps.traces.services.storage import store_upload
from tests.fixtures import make_images as img
from tests.pae.world import World, proof

pytestmark = [pytest.mark.django_db, pytest.mark.api]

FINALS = "/api/v1/finals/"
GOTENBERG = "http://gotenberg.test"
CONVERT = f"{GOTENBERG}/forms/chromium/convert/html"


def post(client, url, data):
    return client.post(url, data, content_type="application/json")


@pytest.fixture
def composed(client, world: World):
    """Alice compose Concevoir : un texte, une preuve validée (trace avec photo), une image, une réponse."""
    request = FinalRequest.objects.create(
        department=world.promo.geii,
        semester=world.promo.s1,
        title="PAÉ final S1",
        due_at=timezone.now() + timedelta(days=10),
        templates=FinalRequest.Templates.CHOICE,
    )
    request.competences.set([world.design, world.verify])
    world.alice.first_name, world.alice.last_name = "Alice", "Martin"
    world.alice.save()
    stored = store_upload(SimpleUploadedFile("vue.png", img.png_rgba()), user=world.alice)
    TraceFile.objects.create(trace=world.trace, stored_file=stored, caption="Vue de dessus", order=0)
    validated = proof(world, title="Alimentation 5 V", outcomes=[world.a1], state=Proof.State.VALIDATED)
    validated.analysis = {"why": "Ondulation sous 50 mV.", "how": "", "mine": ""}
    validated.save()
    client.force_login(world.alice)
    final = client.get(FINALS).json()[0]
    url = f"{FINALS}{final['uuid']}/"
    part = final["parts"][0]["id"]
    for data in [
        {"kind": "text", "text": "Mon *année* <b>de</b> # conception."},
        {"kind": "proof", "proof": str(validated.pk)},
    ]:
        assert post(client, f"{url}add-block/", {"part": part, **data}).status_code == 200
    photo = SimpleUploadedFile("carte.png", img.png_rgba(30, 30))
    assert client.post(f"{url}add-image/", {"part": part, "file": photo, "caption": "La carte"}).status_code == 200
    post(client, f"{url}set-criterion/", {"part": part, "criterion": "result", "text": "Un prototype qui marche."})
    return url, validated


def export(client, url, kind="html", view=None):
    query = f"?as={kind}" + (f"&view={view}" if view else "")
    return client.get(f"{url}export/{query}")


def test_html_trame_guidee(client, composed):
    url, _ = composed
    response = export(client, url)
    assert response.status_code == 200
    assert response["Content-Type"] == "text/html; charset=utf-8"
    assert response["Content-Disposition"] == 'attachment; filename="pae-final-alice-martin.html"'
    html = response.content.decode()
    assert "<h1>PAÉ final S1</h1>" in html
    assert "Document guidé" in html and "En cours" in html
    assert "Compétence 1 : Concevoir" in html
    assert "AC11.01" in html and "AC11.02" in html
    assert "Alimentation 5 V" in html and "Ondulation sous 50 mV." in html
    assert "Mon *année* &lt;b&gt;de&lt;/b&gt; # conception." in html  # échappé
    assert "Un prototype qui marche." in html
    assert "Image : La carte" in html and "<img" not in html  # citée, pas intégrée
    assert "Fichiers : Vue de dessus" in html


def test_trame_libre_dans_l_ordre_de_l_etudiant(client, composed):
    url, _ = composed
    post(client, f"{url}set-template/", {"template": "free"})
    html = export(client, url).content.decode()
    assert "Document libre" in html
    order = [html.index(s) for s in ["Mon *année*", "Alimentation 5 V", "Image : La carte", "Un prototype"]]
    assert order == sorted(order)
    assert "Synthèse selon les 5 critères" not in html


def test_vue_jury(client, composed):
    url, _ = composed
    response = export(client, url, view="jury")
    assert response["Content-Disposition"] == 'attachment; filename="pae-final-jury-alice-martin.html"'
    html = response.content.decode()
    assert "Vue jury" in html
    assert "1 AC sur 2 couverts par une preuve" in html
    assert "<td>P1</td>" in html
    assert "aucune preuve" in html
    assert "P1. Alimentation 5 V" in html
    assert html.count("non rédigé") == 9  # 4 critères pour Concevoir, 5 pour Vérifier


def test_markdown(client, composed):
    url, _ = composed
    response = export(client, url, "markdown", "jury")
    assert response["Content-Type"] == "text/markdown; charset=utf-8"
    assert response["Content-Disposition"].endswith('.md"')
    text = response.content.decode()
    assert text.startswith("# PAÉ final S1\n")
    assert "## Compétence 1 : Concevoir" in text
    assert "| AC11.01 |" in text and "| P1 |" in text
    assert "Mon \\*année\\* &lt;b&gt;de&lt;/b&gt; # conception." in text  # rendu inerte
    assert "\n\n\n" not in text
    guided = export(client, url, "markdown").content.decode()
    assert "### Synthèse selon les 5 critères" in guided


def test_document_remis_exporte_depuis_l_instantane(client, world, composed):
    url, validated = composed
    assert post(client, f"{url}submit/", {}).status_code == 200
    Proof.objects.filter(pk=validated.pk).update(title="Retitrée après la remise")
    client.force_login(world.promo.staff(Role.DIRECTOR))
    html = export(client, url, view="jury").content.decode()
    assert "Alimentation 5 V" in html and "Retitrée" not in html
    assert "Remis le" in html and "tel que remis le" in html


def test_qui_peut_exporter(client, world, composed):
    url, _ = composed
    client.force_login(world.promo.bruno.student)
    assert export(client, url).status_code == 404
    client.force_login(world.alice)
    assert export(client, url, "docx").status_code == 400
    assert export(client, url, view="frise").status_code == 400


@pytest.fixture
def gotenberg(settings):
    settings.GOTENBERG_URL = GOTENBERG
    with respx.mock(assert_all_called=False) as router:
        yield router


def test_pdf_avec_images_jointes(client, composed, gotenberg):
    url, _ = composed
    route = gotenberg.post(CONVERT).mock(return_value=httpx.Response(200, content=b"%PDF-1.7 fictif"))
    response = export(client, url, "pdf", "jury")
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response["Content-Disposition"] == 'attachment; filename="pae-final-jury-alice-martin.pdf"'
    sent = route.calls.last.request.content
    assert sent.count(b'filename="') == 4  # index, pied de page, photo de la trace, image du bloc
    photo = TraceFile.objects.get(caption="Vue de dessus").stored_file
    name = f"{photo.sha256}.{photo.extension}".encode()
    assert b'filename="' + name + b'"' in sent
    assert b'<img src="' + name + b'" alt="Vue de dessus">' in sent
    assert b'alt="La carte"' in sent
    assert b"Image : La carte" not in sent


def test_pdf_indisponible(client, composed, settings):
    url, _ = composed
    settings.GOTENBERG_URL = ""
    response = export(client, url, "pdf")
    assert response.status_code == 503
    assert response.json()["detail"] == "L'export PDF n'est pas activé sur ce serveur."


def test_citation_markdown():
    from apps.pae.templatetags.markdown_export import md_quote

    assert md_quote("Un *mot*\n# pas un titre") == "> Un \\*mot\\*\n> \\# pas un titre"
