"""Vue jury du PAÉ final : AC par AC, preuves numérotées, 5 critères, compléments ; lue depuis la remise."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.authz.roles import Role
from apps.finals.jury import jury_view
from apps.finals.models import FinalEvent, FinalPortfolio, FinalRequest
from apps.pae.models import Proof
from tests.pae.world import World, proof

pytestmark = [pytest.mark.django_db, pytest.mark.api]

FINALS = "/api/v1/finals/"


def post(client, url, data):
    return client.post(url, data, content_type="application/json")


@pytest.fixture
def composed(client, world: World):
    """Alice compose la partie Concevoir : deux preuves, deux critères, un texte ; renvoie l'URL."""
    request = FinalRequest.objects.create(
        department=world.promo.geii, semester=world.promo.s1, due_at=timezone.now() + timedelta(days=10)
    )
    request.competences.set([world.design, world.verify])
    client.force_login(world.alice)
    final = client.get(FINALS).json()[0]
    url = f"{FINALS}{final['uuid']}/"
    part = final["parts"][0]["id"]
    first = proof(world, title="Alimentation", outcomes=[world.a1], state=Proof.State.VALIDATED)
    second = proof(world, title="Mesures", outcomes=[world.a1], state=Proof.State.VALIDATED)
    for data in [
        {"kind": "text", "text": "Introduction."},
        {"kind": "proof", "proof": str(first.pk)},
        {"kind": "proof", "proof": str(second.pk)},
    ]:
        assert post(client, f"{url}add-block/", {"part": part, **data}).status_code == 200
    for criterion, text in [("critical", "Trop lent."), ("result", "Un prototype.")]:
        post(client, f"{url}set-criterion/", {"part": part, "criterion": criterion, "text": text})
    return url, first


def test_vue_jury_d_un_document_en_cours(client, composed):
    url, _ = composed
    final = client.get(url).json()
    assert final["read_from"] == "live"
    assert final["snapshot_at"] is None
    design, verify = final["parts"]
    blocks = {b["id"]: b for b in design["blocks"]}
    jury = design["jury"]

    assert [blocks[b]["proof"]["title"] for b in jury["proofs"]] == ["Alimentation", "Mesures"]
    assert [(o["code"], [blocks[b]["proof"]["title"] for b in o["proofs"]]) for o in jury["outcomes"]] == [
        ("AC11.01", ["Alimentation", "Mesures"]),
        ("AC11.02", []),
    ]
    assert jury["covered"] == 1
    # Les 5 critères dans l'ordre du PN, qu'ils soient rédigés ou non.
    assert [(c["criterion"], blocks[c["block"]]["text"] if c["block"] else None) for c in jury["criteria"]] == [
        ("result", "Un prototype."),
        ("approach", None),
        ("justification", None),
        ("critical", "Trop lent."),
        ("adaptation", None),
    ]
    assert [blocks[b]["text"] for b in jury["complements"]] == ["Introduction."]

    criteria = ["result", "approach", "justification", "critical", "adaptation"]
    assert verify["jury"] == {
        "proofs": [],
        "outcomes": [{"code": "AC12.01", "proofs": []}],
        "covered": 0,
        "criteria": [{"criterion": c, "block": None} for c in criteria],
        "complements": [],
    }


def test_document_remis_lu_depuis_l_instantane(client, world, composed):
    url, first = composed
    assert post(client, f"{url}submit/", {}).status_code == 200
    event = FinalEvent.objects.get(kind=FinalEvent.Kind.SUBMITTED)
    assert "jury" not in event.snapshot["parts"][0]  # recalculée à la lecture

    # Après la remise, la preuve est dévalidée et retitrée, la trace modifiée.
    original = world.trace.title
    Proof.objects.filter(pk=first.pk).update(state=Proof.State.REWORK, title="Retitrée")
    world.trace.title = "Trace modifiée"
    world.trace.save()

    # Le référent lit le document tel que remis.
    client.force_login(world.promo.staff(Role.DIRECTOR))
    final = client.get(url).json()
    assert final["read_from"] == "snapshot"
    assert final["snapshot_at"] is not None
    design = final["parts"][0]
    blocks = {b["id"]: b for b in design["blocks"]}
    assert [blocks[b]["proof"]["title"] for b in design["jury"]["proofs"]] == ["Alimentation", "Mesures"]
    assert blocks[design["jury"]["proofs"][0]]["proof"]["state"] == "validated"
    assert blocks[design["jury"]["proofs"][0]]["proof"]["traces"][0]["title"] == original
    assert design["jury"]["covered"] == 1

    # Débloqué, il redevient le document en cours.
    response = post(client, f"{url}unlock/", {"until": (timezone.now() + timedelta(days=3)).isoformat()})
    assert response.status_code == 200, response.content
    assert response.json()["read_from"] == "live"
    titles = [b["proof"]["title"] for b in response.json()["parts"][0]["blocks"] if b["kind"] == "proof"]
    assert titles == ["Retitrée", "Mesures"]


def test_instantane_sans_blocs_ignore(client, world, composed):
    url, _ = composed
    post(client, f"{url}submit/", {})
    FinalEvent.objects.update(snapshot={"parts": [{"text": "Ancienne forme, d'avant les blocs."}]})
    final = client.get(url).json()
    assert final["state"] == FinalPortfolio.State.SUBMITTED
    assert final["read_from"] == "live"
    assert len(final["parts"][0]["jury"]["proofs"]) == 2


def test_jury_view_tolere_un_bloc_incomplet():
    part = {
        "outcomes": [{"code": "AC11.01"}],
        "blocks": [
            {"id": 1, "kind": "proof", "proof": None},  # preuve disparue
            {"id": 2, "kind": "trace", "trace": None},
            {"id": 3, "kind": "criterion", "criterion": "result", "text": "x"},
        ],
    }
    jury = jury_view(part)
    assert jury["proofs"] == []
    assert jury["outcomes"] == [{"code": "AC11.01", "proofs": []}]
    assert jury["criteria"][0] == {"criterion": "result", "block": 3}
    assert jury["complements"] == [2]
