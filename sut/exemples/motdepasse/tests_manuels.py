"""Tests écrits à la main pour l'évaluation des mots de passe (approche classique)."""
import importlib.util
import os
from pathlib import Path

import pytest

_chemin = os.environ.get("VERITWIN_SUT", str(Path(__file__).parent / "versions" / "v1_0.py"))
_spec = importlib.util.spec_from_file_location("module_teste", _chemin)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
evaluer_mot_de_passe = _module.evaluer_mot_de_passe


def test_mot_de_passe_moyen():
    assert evaluer_mot_de_passe("Bonjour2026") == {"valide": True, "force": "moyen"}


def test_mot_de_passe_trop_court():
    assert evaluer_mot_de_passe("abc") == {"valide": False, "force": "faible"}


def test_mot_de_passe_fort():
    assert evaluer_mot_de_passe("Super!Secret#2026") == {"valide": True, "force": "fort"}


def test_sans_majuscule():
    assert evaluer_mot_de_passe("bonjour2026")["valide"] is False


def test_type_invalide():
    with pytest.raises(ValueError):
        evaluer_mot_de_passe(12345678)
