"""Tests unitaires : exécution isolée du code et comparaison des résultats."""
import pytest

from veritwin.runner import ErreurExecution, afficher, entrees_texte, executer, formater, identiques
from veritwin.sujet import Sujet


def sujet(fonction="f", params=("a",)):
    return Sujet(id="t", nom="t", domaine="t", spec="t", source="", fonction=fonction, params=list(params),
                 version={"id": "t", "nom": "t", "desc": "", "bugs": []})


def cas(*valeurs, params=("a",)):
    return [{"id": i, "entrees": dict(zip(params, v if isinstance(v, tuple) else (v,)))} for i, v in enumerate(valeurs)]


# ------------------------------------------------------------ comparaison (oracle)
class TestIdentiques:
    @pytest.mark.parametrize("a, b", [(90.0, 90.0), (90.0, 90.0004), (1, 1.0), ("Bien", "Bien"), (None, None),
                                      ({"m": 14.0, "x": "Bien"}, {"m": 14.0, "x": "Bien"}), ([1, 2], [1, 2])])
    def test_valeurs_egales(self, a, b):
        assert identiques({"valeur": a}, {"valeur": b})

    @pytest.mark.parametrize("a, b", [(90.0, 90.01), (100.0, 90.0), ("Bien", "Assez bien"), (True, 1), (False, 0),
                                      ({"m": 14.0}, {"m": 14.0, "x": 1}), ([1, 2], [1, 2, 3])])
    def test_valeurs_differentes(self, a, b):
        assert not identiques({"valeur": a}, {"valeur": b})

    def test_meme_exception(self):
        assert identiques({"exception": "ValueError"}, {"exception": "ValueError"})

    def test_exception_contre_valeur(self):
        assert not identiques({"exception": "ValueError"}, {"valeur": 4.9})

    def test_exceptions_differentes(self):
        assert not identiques({"exception": "ValueError"}, {"exception": "TypeError"})

    def test_exceptions_hors_cahier_des_charges_equivalentes(self):
        prevues = {"ValueError"}
        assert identiques({"exception": "TypeError"}, {"exception": "InvalidOperation"}, prevues)
        assert not identiques({"exception": "ValueError"}, {"exception": "TypeError"}, prevues)   # erreur exigée
        assert not identiques({"exception": "TypeError"}, {"valeur": 3}, prevues)                 # plante contre répond


class TestAffichage:
    @pytest.mark.parametrize("v, attendu", [(90.0, "90.00"), (54.8985, "54.8985"), (True, "True"), (None, "None"),
                                            ("Bien", '"Bien"'), ({"a": 1.5}, "{a: 1.50}"), (float("nan"), "nan")])
    def test_afficher(self, v, attendu):
        assert afficher(v) == attendu

    def test_formater_exception(self):
        assert formater({"exception": "ValueError", "message": "x"}) == "ValueError"

    def test_entrees_texte(self):
        assert entrees_texte({"total": 100, "vip": False}) == "total=100, vip=False"


# ------------------------------------------------------------ exécution isolée
class TestExecuter:
    def test_resultats_et_exceptions(self):
        source = "def f(a):\n    if a < 0:\n        raise ValueError('négatif')\n    return a * 2\n"
        res = executer(source, sujet(), cas(3, -1))
        assert res[0] == {"valeur": 6}
        assert res[1]["exception"] == "ValueError"

    def test_plusieurs_parametres_dans_l_ordre(self):
        source = "def f(a, b):\n    return a - b\n"
        res = executer(source, sujet(params=("a", "b")), cas((10, 3), params=("a", "b")))
        assert res[0]["valeur"] == 7

    def test_resultat_dictionnaire_avec_accents(self):
        source = "def f(a):\n    return {'mention': 'Très bien', 'note': a}\n"
        assert executer(source, sujet(), cas(16.5))[0]["valeur"] == {"mention": "Très bien", "note": 16.5}

    def test_boucle_infinie_interrompue(self):
        with pytest.raises(ErreurExecution, match="Délai dépassé"):
            executer("def f(a):\n    while True:\n        pass\n", sujet(), cas(1), delai=3)

    def test_erreur_de_syntaxe(self):
        with pytest.raises(ErreurExecution):
            executer("def f(a)\n    return a\n", sujet(), cas(1))

    def test_fonction_absente(self):
        with pytest.raises(ErreurExecution, match="AttributeError"):
            executer("def g(a):\n    return a\n", sujet(), cas(1))
