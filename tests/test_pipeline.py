"""Tests d'intégration du mode code : le pipeline complet, en mode démo (sans vraie IA)."""
import pytest

from sut import catalogue
from veritwin.pipeline import calculer_diff, echantillonner, flux_analyse, flux_banc, nettoyer_code


def evenements(gen):
    return list(gen)


def resume(evts):
    return next(e["data"] for e in evts if e["type"] == "synthese")


def test_version_correcte_sans_fausse_alerte():
    evts = evenements(flux_analyse(lambda: catalogue.sujet_exemple("shopcalc", "v1.0")))
    r = resume(evts)
    assert r["nb_desaccords"] == 0
    assert r["nb_defauts_programme"] == 0
    assert not any(e["type"] == "erreur" for e in evts)


@pytest.mark.parametrize("ex", catalogue.IDS)
def test_release_candidate_trouvee_et_corrigee(ex):
    evts = evenements(flux_analyse(lambda: catalogue.sujet_exemple(ex, "v2.0-rc")))
    r = resume(evts)
    assert r["nb_defauts_programme"] == len(r["bugs_injectes"])
    assert r["corrige"] is True
    assert r["verite_apres"][0] == r["verite_apres"][1]          # identique à la version de référence


def test_les_etapes_arrivent_dans_l_ordre():
    evts = evenements(flux_analyse(lambda: catalogue.sujet_exemple("notes", "v1.1")))
    terminees = [e["id"] for e in evts if e["type"] == "etape" and e["statut"] == "termine"]
    assert terminees == ["testeur", "jumeau", "execution", "arbitre", "docteur", "synthese"]


def test_erreur_affichee_proprement():
    evts = evenements(flux_analyse(lambda: catalogue.sujet_exemple("shopcalc", "v9.9")))
    assert evts[-1]["type"] == "erreur"


def test_code_personnel_refuse_en_mode_demo():
    spec = "La fonction double(x) renvoie le double de x. Si x est négatif, lever ValueError."
    evts = evenements(flux_analyse(lambda: catalogue.sujet_perso(spec, "def double(x):\n    return 2 * x\n")))
    assert evts[-1]["type"] == "erreur" and "mode démo" in evts[-1]["message"]


def test_banc_complet_shopcalc():
    lignes = [e["data"] for e in flux_banc("shopcalc") if e["type"] == "banc_ligne"]
    assert len(lignes) == len(catalogue.exemple("shopcalc").VERSIONS)
    bogues = [l for l in lignes if l["bugs"]]
    assert all(l["veritwin_detecte"] and l["corrige"] for l in bogues)
    assert not any(l["veritwin_detecte"] for l in lignes if not l["bugs"])


class TestOutils:
    def test_nettoyer_code_retire_les_balises(self):
        assert nettoyer_code("```python\ndef f(x):\n    return x\n```") == "def f(x):\n    return x\n"

    def test_diff_marque_ajouts_et_retraits(self):
        types = {l["t"] for l in calculer_diff("a = 1\nb = 2\n", "a = 1\nb = 3\n")}
        assert {"ajout", "retrait"} <= types

    def test_echantillon_limite_et_varie(self):
        des = [{"id": i, "techniques": ["limites" if i % 2 else "hasard"], "programme": "1.00", "jumeau": "2.00"}
               for i in range(100)]
        ech = echantillonner(des, n=10)
        assert len(ech) == 10
        assert {"limites", "hasard"} <= {d["techniques"][0] for d in ech}
