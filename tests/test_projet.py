"""Mode « projet » : import (zip, dossier local, GitHub simulé), analyse des fonctions, exécution dans le projet."""
import io
import zipfile

import pytest

import app as serveur
from sut import catalogue
from veritwin import projet as P
from veritwin.runner import executer


def archive(fichiers, tete="depot-main/"):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for nom, contenu in fichiers.items():
            z.writestr(tete + nom, contenu)
    return b.getvalue()


PROJET = {
    "calc/__init__.py": "",
    "calc/outils.py": "TAUX = 0.2\n",
    "calc/prix.py": ('"""Prix."""\nfrom .outils import TAUX\n\n\n'
                     'def ttc(ht):\n    """Renvoie le prix TTC (TVA à 20 %). ValueError si ht < 0."""\n'
                     '    if ht < 0:\n        raise ValueError("négatif")\n    return round(ht * (1 + TAUX), 2)\n\n\n'
                     'def _interne(x):\n    return x\n\n\nclass A:\n    def m(self, x):\n        return x\n'),
    "script.py": "import calc.prix\n\n\ndef double(x):\n    return 2 * x\n\n\ndef etoile(*a):\n    return a\n",
    "casse.py": "def f(:\n",
    ".git/config": "x",
    "node_modules/m.py": "def cache(x):\n    return x\n",
    "../evasion.py": "def mal(x):\n    return x\n",
}


@pytest.fixture(autouse=True)
def dossier_temporaire(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "DOSSIER", tmp_path / "projets")
    P.PROJETS.clear()


def test_import_zip_et_analyse():
    p = P.importer_zip(archive(PROJET), "depot.zip")
    assert (p.racine / "calc" / "prix.py").exists()            # dossier de tête retiré
    assert not (p.racine / ".git").exists() and not (p.racine / "node_modules").exists()
    assert not (p.racine.parent / "evasion.py").exists()        # pas de sortie du dossier
    s = P.scanner(p)
    fonctions = {f["nom"]: f for x in s["fichiers"] for f in x["fonctions"]}
    assert set(fonctions) == {"ttc", "double"}                  # ni _interne, ni *args, ni méthodes
    assert fonctions["ttc"]["doc"].startswith("Renvoie le prix TTC")
    assert any(x["erreur"] for x in s["fichiers"] if x["fichier"] == "casse.py")
    assert s["nb_ignorees"] >= 2


def test_emplacement_import(tmp_path):
    p = P.importer_zip(archive(PROJET), "depot.zip")
    assert P.emplacement_import(p.racine, "calc/prix.py") == (p.racine, "calc")
    assert P.emplacement_import(p.racine, "script.py") == (p.racine, "")


def test_execution_dans_le_projet_avec_import_relatif():
    p = P.importer_zip(archive(PROJET), "depot.zip")
    sujet = catalogue.sujet_projet(p.cle, "calc/prix.py", "ttc", "Fonction ttc(ht) : prix TTC, TVA 20 %. ValueError si ht < 0.")
    assert sujet.signature == "ttc(ht)"
    res = executer(sujet.source, sujet, [{"entrees": {"ht": 10}}, {"entrees": {"ht": -1}}])
    assert res[0] == {"valeur": 12.0} and res[1]["exception"] == "ValueError"


def test_import_local_copie_le_dossier(tmp_path):
    src = tmp_path / "mon_projet"
    for nom, contenu in PROJET.items():
        if ".." in nom:
            continue
        (src / nom).parent.mkdir(parents=True, exist_ok=True)
        (src / nom).write_text(contenu, encoding="utf-8")
    p = P.importer_local(str(src))
    assert p.racine != src and (p.racine / "script.py").exists() and not (p.racine / "node_modules").exists()
    with pytest.raises(P.ErreurProjet):
        P.importer_local(str(tmp_path / "absent"))


def test_projet_sans_code():
    with pytest.raises(P.ErreurProjet, match="Aucun fichier de code"):
        P.importer_zip(archive({"README.md": "x"}), "vide.zip")


def test_lecture_hors_projet_refusee():
    p = P.importer_zip(archive(PROJET), "depot.zip")
    with pytest.raises(P.ErreurProjet):
        P.lire_fichier(p, "../../app.py")


@pytest.mark.parametrize("url, attendu", [
    ("https://github.com/u/depot", ("u", "depot", None, None)),
    ("github.com/u/depot.git", ("u", "depot", None, None)),
    ("https://github.com/u/depot/tree/dev/src/lib", ("u", "depot", "dev", "src/lib")),
])
def test_adresse_github(url, attendu):
    assert P.analyser_url_github(url) == attendu


def test_adresse_github_invalide():
    with pytest.raises(P.ErreurProjet):
        P.analyser_url_github("https://gitlab.com/u/depot")


def test_import_github_sous_dossier(monkeypatch):
    vu = {}
    monkeypatch.setattr(P, "telecharger", lambda url: vu.setdefault("url", url) and archive(PROJET))
    p = P.importer_github("https://github.com/u/depot/tree/main/calc")
    assert vu["url"] == "https://github.com/u/depot/archive/main.zip"
    assert (p.racine / "prix.py").exists() and not (p.racine / "script.py").exists()


def test_api_zip_puis_analyse():
    c = serveur.app.test_client()
    r = c.post("/api/projet/zip", data={"archive": (io.BytesIO(archive(PROJET)), "depot.zip")},
               content_type="multipart/form-data")
    d = r.get_json()
    assert r.status_code == 200 and d["nb_fonctions"] == 2
    assert c.get(f"/api/projet/{d['cle']}/fichier?chemin=script.py").get_json()["code"].startswith("import calc")
    r = c.post(f"/api/projet/{d['cle']}/preparer", json={"fichier": "calc/prix.py", "fonction": "ttc", "spec": "court"})
    assert r.status_code == 400
    r = c.post(f"/api/projet/{d['cle']}/preparer",
               json={"fichier": "calc/prix.py", "fonction": "ttc", "spec": "Fonction ttc(ht) : prix TTC avec TVA de 20 %."})
    assert r.status_code == 200 and r.get_json()["signature"] == "ttc(ht)"


def test_api_chemin_local_invalide():
    r = serveur.app.test_client().post("/api/projet/local", json={"chemin": "Z:/nexiste/pas"})
    assert r.status_code == 400 and "introuvable" in r.get_json()["erreur"]
