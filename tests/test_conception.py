"""Tests unitaires : lecture des fonctions et conception des cas de test."""
import math

import pytest

from veritwin.sujet import ErreurSujet, analyser_signature
from veritwin.testeur import (MAX_COMBINAISONS, cas_du_testeur, cas_hasard, cas_limites_combinees, concevoir,
                              fusionner)


class TestSignature:
    def test_premiere_fonction_publique(self):
        assert analyser_signature("def _aide(x): pass\ndef prix(total, vip): pass\n") == ("prix", ["total", "vip"])

    def test_fonction_choisie_par_nom(self):
        assert analyser_signature("def a(x): pass\ndef b(y, z): pass\n", "b") == ("b", ["y", "z"])

    @pytest.mark.parametrize("code, message", [
        ("def f(x)\n  pass\n", "syntaxe"),
        ("x = 1\n", "aucune fonction"),
        ("def f(*args): pass\n", "args"),
        ("def f(): pass\n", "aucun paramètre"),
    ])
    def test_codes_refuses(self, code, message):
        with pytest.raises(ErreurSujet, match=message):
            analyser_signature(code)

    def test_fonction_introuvable(self):
        with pytest.raises(ErreurSujet, match="introuvable"):
            analyser_signature("def f(x): pass\n", "g")


class TestCasDuTesteur:
    def test_entrees_completes_seulement(self):
        analyse = {"cas": [{"entrees": {"a": 1, "b": 2}, "technique": "valeurs limites"},
                           {"entrees": {"a": 1}, "technique": "limites"}]}
        cas = cas_du_testeur(analyse, ["a", "b"])
        assert len(cas) == 1
        assert cas[0]["technique"] == "limites"

    def test_nan_et_infini_rejetes(self):
        analyse = {"cas": [{"entrees": {"a": math.nan}}, {"entrees": {"a": math.inf}}, {"entrees": {"a": 2.5}}]}
        assert [c["entrees"]["a"] for c in cas_du_testeur(analyse, ["a"])] == [2.5]

    def test_technique_inconnue_par_defaut(self):
        assert cas_du_testeur({"cas": [{"entrees": {"a": 1}, "technique": "??"}]}, ["a"])[0]["technique"] == "partitions"


class TestValeursLimites:
    def test_produit_cartesien(self):
        cas = cas_limites_combinees({"valeurs_test": {"a": [1, 2], "b": [True, False]}}, ["a", "b"])
        assert len(cas) == 4

    def test_plafond_de_combinaisons(self):
        vt = {"a": list(range(20)), "b": list(range(20))}
        assert len(cas_limites_combinees({"valeurs_test": vt}, ["a", "b"])) == MAX_COMBINAISONS

    def test_parametre_manquant(self):
        assert cas_limites_combinees({"valeurs_test": {"a": [1]}}, ["a", "b"]) == []


class TestHasardEtFusion:
    def test_hasard_respecte_les_types(self):
        connus = [{"entrees": {"n": 5, "t": "abc", "v": True}}, {"entrees": {"n": 9, "t": "x", "v": False}}]
        for c in cas_hasard(["n", "t", "v"], connus, n=30):
            assert isinstance(c["entrees"]["n"], int)
            assert isinstance(c["entrees"]["t"], str)
            assert isinstance(c["entrees"]["v"], bool)

    def test_hasard_reproductible(self):
        connus = [{"entrees": {"x": 1.5}}, {"entrees": {"x": 99.0}}]
        assert cas_hasard(["x"], connus) == cas_hasard(["x"], connus)

    def test_fusion_credite_chaque_technique(self):
        cas = fusionner([[{"entrees": {"a": 1}, "technique": "limites"}],
                         [{"entrees": {"a": 1}, "technique": "hasard"}, {"entrees": {"a": 2}, "technique": "hasard"}]])
        assert len(cas) == 2
        assert cas[0]["techniques"] == ["limites", "hasard"]
        assert [c["id"] for c in cas] == [1, 2]

    def test_concevoir_ajoute_le_hasard(self):
        cas = concevoir({"cas": [{"entrees": {"a": 3}, "technique": "partitions"}]}, ["a"])
        assert any("hasard" in c["techniques"] for c in cas)
