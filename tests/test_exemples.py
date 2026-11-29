"""Tests du banc d'essai : les exemples et leurs bugs injectés sont-ils corrects ?

Si un bug injecté ne changeait aucun résultat, le banc d'évaluation mesurerait n'importe quoi :
ces tests le garantissent.
"""
import pytest

from sut import catalogue
from veritwin.runner import executer, executer_tests_manuels, identiques
from veritwin.sujet import analyser_signature

EXEMPLES = catalogue.IDS
VERSIONS = [(ex, v["id"]) for ex in EXEMPLES for v in catalogue.exemple(ex).VERSIONS]
BUGS = [(ex, b) for ex in EXEMPLES for b in catalogue.exemple(ex).BUGS]


@pytest.mark.parametrize("ex, vid", VERSIONS)
def test_chaque_version_se_construit(ex, vid):
    source = catalogue.source_version(ex, vid)
    assert analyser_signature(source, catalogue.exemple(ex).FONCTION)[0] == catalogue.exemple(ex).FONCTION


@pytest.mark.parametrize("ex", EXEMPLES)
def test_la_reference_passe_ses_tests_manuels(ex):
    tm = executer_tests_manuels(catalogue.exemple(ex).REFERENCE, catalogue.exemple(ex).TESTS_MANUELS)
    assert tm["total"] > 0 and tm["echecs"] == 0, tm["details"]


@pytest.mark.parametrize("ex", EXEMPLES)
def test_le_jumeau_de_demo_est_conforme_a_la_reference(ex):
    """Le jumeau préenregistré doit donner les mêmes résultats que la version correcte."""
    sujet = catalogue.sujet_exemple(ex, "v1.0")
    cas = [{"id": i, "entrees": c["entrees"]} for i, c in enumerate(sujet.demo.TESTEUR["cas"])]
    ref = executer(sujet.reference, sujet, cas)
    jum = executer(sujet.demo.JUMEAU, sujet, cas)
    assert all(identiques(a, b) for a, b in zip(ref, jum))


@pytest.mark.parametrize("ex, bug", BUGS)
def test_chaque_bug_injecte_change_un_resultat(ex, bug):
    """Chaque bug doit être observable : au moins un cas du Testeur ou du hasard le révèle."""
    from veritwin.testeur import concevoir
    sujet = catalogue.sujet_exemple(ex, "v1.0")
    cas = concevoir(sujet.demo.TESTEUR, sujet.params)
    ref = executer(sujet.reference, sujet, cas)
    bogue = executer(catalogue.source_bugs(ex, [bug]), sujet, cas)
    assert any(not identiques(a, b) for a, b in zip(ref, bogue)), f"{bug} n'est révélé par aucun cas"
