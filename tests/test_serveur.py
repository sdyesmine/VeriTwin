"""Tests d'intégration du serveur web (API)."""
import json

import pytest

import app as serveur


@pytest.fixture
def client():
    return serveur.app.test_client()


def test_page_d_accueil(client):
    r = client.get("/")
    assert r.status_code == 200 and b"VeriTwin" in r.data


def test_configuration(client):
    d = client.get("/api/config").get_json()
    assert d["mode"] == "demo"
    assert [e["id"] for e in d["exemples"]] == ["shopcalc", "notes", "motdepasse"]


def test_code_personnel_valide(client):
    r = client.post("/api/perso", json={"spec": "La fonction double(x) renvoie le double de x.", "code": "def double(x):\n    return 2 * x\n"})
    assert r.status_code == 200 and r.get_json()["signature"] == "double(x)"


@pytest.mark.parametrize("corps, message", [
    ({"spec": "La fonction double(x) renvoie le double.", "code": "def double(x)\n"}, "syntaxe"),
    ({"spec": "court", "code": "def f(x): return x\n"}, "trop court"),
])
def test_code_personnel_refuse(client, corps, message):
    r = client.post("/api/perso", json=corps)
    assert r.status_code == 400 and message in r.get_json()["erreur"]


def test_site_web_adresse_invalide(client):
    r = client.post("/api/web/preparer", json={"url": "saucedemo.com"})
    assert r.status_code == 400


def test_site_web_cle_inconnue(client):
    assert client.get("/api/web?cle=inconnue").status_code == 404


def test_analyse_en_direct(client):
    r = client.get("/api/analyse?exemple=motdepasse&version=v1.1")
    types = [json.loads(l[6:])["type"] for l in r.data.decode().splitlines() if l.startswith("data: ")]
    assert types[0] == "debut" and types[-1] == "fin"


def test_nan_converti_pour_le_navigateur():
    assert serveur.json_navigateur({"a": [float("nan"), 1.0]}) == {"a": ["nan", 1.0]}
