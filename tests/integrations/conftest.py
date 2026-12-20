"""Un ScoDoc simulé (respx) et un connecteur GEII prêt à synchroniser."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest
import respx

from apps.integrations.models import Connector
from tests.factories import DepartmentFactory, ProgrammeFactory, TrackFactory

from .scodoc_data import BASE, data


@dataclass
class FakeScoDoc:
    router: respx.MockRouter
    formsemestres: list[dict[str, Any]]
    students: dict[int, list[dict[str, Any]]]
    long: dict[int, list[dict[str, Any]]]
    tokens: int = 0
    failing: set[int] = field(default_factory=set)  # formsemestres qui répondent 503
    requests: list[httpx.Request] = field(default_factory=list)


@pytest.fixture
def scodoc(monkeypatch):
    monkeypatch.setenv("SCODOC_TEST_USERNAME", "jalonia-lecture")
    monkeypatch.setenv("SCODOC_TEST_PASSWORD", "mot-de-passe-factice")
    formsemestres, students, long = data()
    with respx.mock(base_url=BASE, assert_all_called=False) as router:
        fake = FakeScoDoc(router, formsemestres, students, long)

        def token(request: httpx.Request) -> httpx.Response:
            fake.tokens += 1
            return httpx.Response(200, json={"token": f"jeton-{fake.tokens}"})

        def listing(request: httpx.Request, fs_id: str, long: str = "") -> httpx.Response:
            fake.requests.append(request)
            if int(fs_id) in fake.failing:
                return httpx.Response(503)
            source = fake.long if long else fake.students
            return httpx.Response(200, json=source.get(int(fs_id), []))

        router.post("/api/tokens").mock(side_effect=token)
        router.get("/api/departement/GEII/formsemestres_courants").mock(
            side_effect=lambda request: httpx.Response(200, json=fake.formsemestres)
        )
        router.get(url__regex=rf"^{BASE}/api/formsemestre/(?P<fs_id>\d+)/etudiants(?P<long>/long)?/query").mock(
            side_effect=listing
        )
        yield fake


@pytest.fixture
def connector(db):
    department = DepartmentFactory.create(code="GEII")
    programme = ProgrammeFactory()
    for code in ("ARI", "EGE", "ESE"):
        TrackFactory(programme=programme, code=code, name=code)
    return Connector.objects.create(
        department=department,
        base_url=BASE,
        remote_department="GEII",
        secret_ref="SCODOC_TEST",
        track_map={"AII": "ARI", "EME": "EGE"},
    )
