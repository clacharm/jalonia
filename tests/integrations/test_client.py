"""Client ScoDoc : jeton, Bearer, nouvel essai après un 401, erreurs sans identifiants."""

from __future__ import annotations

import httpx
import pytest
import respx

from apps.integrations.scodoc.client import ScoDocAuthError, ScoDocClient, ScoDocError

from .scodoc_data import BASE

pytestmark = pytest.mark.unit

PASSWORD = "mot-de-passe-factice"


def client() -> ScoDocClient:
    return ScoDocClient(BASE + "/", "jalonia-lecture", PASSWORD)


@respx.mock(base_url=BASE)
def test_jeton_puis_bearer(respx_mock):
    token = respx_mock.post("/api/tokens").respond(200, json={"token": "abc"})
    route = respx_mock.get("/api/departement/GEII/formsemestres_courants").respond(200, json=[{"id": 1}])
    with client() as c:
        assert c.current_formsemestres("GEII") == [{"id": 1}]
        c.current_formsemestres("GEII")
    assert token.call_count == 1  # le jeton est gardé
    assert token.calls[0].request.headers["Authorization"].startswith("Basic ")
    assert route.calls[0].request.headers["Authorization"] == "Bearer abc"


@respx.mock(base_url=BASE)
def test_inscrits_formats_court_et_long(respx_mock):
    respx_mock.post("/api/tokens").respond(200, json={"token": "abc"})
    short = respx_mock.get("/api/formsemestre/7/etudiants/query", params={"etat": "I"}).respond(200, json=[])
    long = respx_mock.get("/api/formsemestre/7/etudiants/long/query", params={"etat": "I"}).respond(200, json=[])
    with client() as c:
        c.students(7)
        c.students(7, long=True)
    assert short.called and long.called


@respx.mock(base_url=BASE)
def test_401_redemande_un_jeton_une_fois(respx_mock):
    respx_mock.post("/api/tokens").mock(
        side_effect=[httpx.Response(200, json={"token": "vieux"}), httpx.Response(200, json={"token": "neuf"})]
    )
    route = respx_mock.get("/api/departement/GEII/formsemestres_courants").mock(
        side_effect=[httpx.Response(401), httpx.Response(200, json=[])]
    )
    with client() as c:
        assert c.current_formsemestres("GEII") == []
    assert route.calls[1].request.headers["Authorization"] == "Bearer neuf"


@respx.mock(base_url=BASE)
def test_401_persistant(respx_mock):
    respx_mock.post("/api/tokens").respond(200, json={"token": "abc"})
    respx_mock.get("/api/departement/GEII/formsemestres_courants").respond(401)
    with client() as c, pytest.raises(ScoDocAuthError, match="jeton"):
        c.current_formsemestres("GEII")


@pytest.mark.security
@pytest.mark.parametrize(
    ("response", "error", "message"),
    [
        (httpx.Response(401), ScoDocAuthError, "refuse les identifiants"),
        (httpx.Response(500), ScoDocError, "HTTP 500"),
        (httpx.Response(200, json={}), ScoDocError, "pas renvoyé de jeton"),
        (httpx.Response(200, text="<html>"), ScoDocError, "pas du JSON"),
    ],
)
@respx.mock(base_url=BASE)
def test_jeton_refuse(respx_mock, response, error, message):
    respx_mock.post("/api/tokens").mock(return_value=response)
    with client() as c, pytest.raises(error, match=message) as exc:
        c.current_formsemestres("GEII")
    assert PASSWORD not in str(exc.value)


@respx.mock(base_url=BASE)
def test_injoignable(respx_mock):
    respx_mock.post("/api/tokens").mock(side_effect=httpx.ConnectError("refusé"))
    with client() as c, pytest.raises(ScoDocError, match="injoignable"):
        c.current_formsemestres("GEII")


@respx.mock(base_url=BASE)
def test_requete_en_erreur(respx_mock):
    respx_mock.post("/api/tokens").respond(200, json={"token": "abc"})
    respx_mock.get("/api/formsemestre/7/etudiants/query").mock(side_effect=httpx.ReadTimeout("lent"))
    respx_mock.get("/api/departement/GEII/formsemestres_courants").respond(404)
    with client() as c:
        with pytest.raises(ScoDocError, match="injoignable"):
            c.students(7)
        with pytest.raises(ScoDocError, match="HTTP 404"):
            c.current_formsemestres("GEII")


@respx.mock(base_url=BASE)
def test_reponse_qui_n_est_pas_une_liste(respx_mock):
    respx_mock.post("/api/tokens").respond(200, json={"token": "abc"})
    respx_mock.get("/api/departement/GEII/formsemestres_courants").respond(200, json={"erreur": "x"})
    with client() as c, pytest.raises(ScoDocError, match="liste de formsemestres"):
        c.current_formsemestres("GEII")
