"""Note du jury : réglage du département, saisie, avertissement d'incohérence ; évaluation publiée dans les exports."""

from __future__ import annotations

import uuid

import pytest

from apps.authz.roles import Role, ScopeType
from tests.finals.test_final_assessment import build, detail, post, rated

pytestmark = [pytest.mark.django_db, pytest.mark.api]


def setting_url(promo) -> str:
    return f"/api/v1/departments/{promo.geii.code}/jury-grade"


def put(client, url, data):
    return client.put(url, data, content_type="application/json")


def enable(client, promo, director, minimum=10):
    client.force_login(director)
    response = put(client, setting_url(promo), {"enabled": True, "scale": 20, "coefficient": 2, "minimum": minimum})
    assert response.status_code == 200, response.content
    return response.json()


def test_reglage_de_la_note(client, promo):
    director = promo.staff(Role.DIRECTOR)
    teacher = promo.staff(Role.SITUATION_TEACHER, ScopeType.SITUATION, uuid.uuid4())
    client.force_login(teacher)
    assert client.get(setting_url(promo)).json() == {"enabled": False, "scale": 20, "coefficient": 1, "minimum": None}
    assert put(client, setting_url(promo), {"enabled": True}).status_code == 403
    client.force_login(promo.alice.student)
    assert client.get(setting_url(promo)).status_code == 404
    assert client.get("/api/v1/departments/INCONNU/jury-grade").status_code in (403, 404)

    assert enable(client, promo, director) == {"enabled": True, "scale": 20, "coefficient": 2.0, "minimum": 10.0}
    promo.geii.refresh_from_db()
    assert promo.geii.settings["jury_grade"]["scale"] == 20
    invalid = put(client, setting_url(promo), {"enabled": True, "scale": 20, "coefficient": 1, "minimum": 25})
    assert "minimum" in invalid.json()


def test_note_saisie_avertissement_et_publication(client, promo):
    url, part, (member, _), student, director = build(client, promo, 4)
    client.force_login(student)
    post(client, f"{url}submit/")

    # Note désactivée : refusée.
    client.force_login(member)
    assert client.get(url).json()["grade_rule"] is None
    assert "pas activée" in str(post(client, f"{url}assess/", {"part": part, "grade": 12}).json()["grade"])

    enable(client, promo, director)
    client.force_login(member)
    assert client.get(url).json()["grade_rule"] == {"enabled": True, "scale": 20, "coefficient": 2.0, "minimum": 10.0}
    assert "entre 0 et 20" in str(post(client, f"{url}assess/", {"part": part, "grade": 21}).json()["grade"])

    post(client, f"{url}assess/", {"part": part, "criteria": rated(), "decision": "A", "text": "Bien."})
    assert "Donnez la note" in detail(post(client, f"{url}publish-assessment/", {"part": part}))

    saved = post(client, f"{url}assess/", {"part": part, "grade": 8.5}).json()["parts"][0]["assessment"]
    assert saved["grade"] == 8.5
    assert saved["warning"] == "Note et décision incohérentes : décision A avec une note inférieure à 10/20."
    published = post(client, f"{url}publish-assessment/", {"part": part})  # l'avertissement ne bloque pas
    assert published.status_code == 200, published.content

    client.force_login(student)
    seen = client.get(url).json()["parts"][0]["assessment"]
    assert seen["grade"] == 8.5

    # Export : l'évaluation publiée, avec la note sur le barème et le coefficient.
    html = client.get(f"{url}export/").content.decode()
    assert "Évaluation du jury" in html and "A (acquis)" in html
    assert "8,5/20 (coefficient 2)" in html and "Bien." in html
    markdown = client.get(f"{url}export/?as=markdown&view=jury").content.decode()
    assert "### Évaluation du jury" in markdown and "8,5/20" in markdown


def test_semestre_impair_sans_note_et_brouillon_jamais_exporte(client, promo):
    url, part, (member, _), student, director = build(client, promo, 5)
    enable(client, promo, director)
    client.force_login(student)
    post(client, f"{url}submit/")
    client.force_login(member)
    assert client.get(url).json()["grade_rule"] is None  # pas de note en semestre impair
    assert "semestre impair" in str(post(client, f"{url}assess/", {"part": part, "grade": 12}).json()["grade"])

    post(client, f"{url}assess/", {"part": part, "criteria": rated(), "text": "Brouillon secret."})
    assert "Brouillon secret." not in client.get(f"{url}export/").content.decode()
    assert "Évaluation du jury" not in client.get(f"{url}export/?as=markdown").content.decode()
