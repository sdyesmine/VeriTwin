"""Tests écrits à la main pour ShopCalc (approche classique, « chemin heureux »).

Ils servent de point de comparaison avec VeriTwin et de tests de régression
pour valider les corrections proposées par l'IA.
"""
import importlib.util
import os
from pathlib import Path

import pytest

_chemin = os.environ.get("VERITWIN_SUT", str(Path(__file__).parent / "versions" / "v1_0.py"))
_spec = importlib.util.spec_from_file_location("module_teste", _chemin)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
calculer_prix = _module.calculer_prix


def test_petit_panier_avec_livraison():
    assert calculer_prix(20, 1, False) == 24.90


def test_panier_moyen_sans_remise():
    assert calculer_prix(60, 2, False) == 60.00


def test_gros_panier_remise_10():
    assert calculer_prix(150, 3, False) == 135.00


def test_gros_panier_vip():
    assert calculer_prix(200, 3, True) == 170.00


def test_vip_petit_panier():
    assert calculer_prix(80, 2, True) == 76.00


def test_lot_de_12_articles():
    assert calculer_prix(150, 12, False) == 130.00


def test_total_negatif_refuse():
    with pytest.raises(ValueError):
        calculer_prix(-5, 1, False)
