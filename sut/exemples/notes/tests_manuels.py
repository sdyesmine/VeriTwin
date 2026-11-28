"""Tests écrits à la main pour le calcul de la mention (approche classique)."""
import importlib.util
import os
from pathlib import Path

import pytest

_chemin = os.environ.get("VERITWIN_SUT", str(Path(__file__).parent / "versions" / "v1_0.py"))
_spec = importlib.util.spec_from_file_location("module_teste", _chemin)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
calculer_mention = _module.calculer_mention


def test_assez_bien():
    assert calculer_mention(12, 12) == {"moyenne": 12.0, "mention": "Assez bien"}


def test_bien():
    assert calculer_mention(15, 15) == {"moyenne": 15.0, "mention": "Bien"}


def test_ajourne():
    assert calculer_mention(8, 8) == {"moyenne": 8.0, "mention": "Ajourné"}


def test_tres_bien():
    assert calculer_mention(18, 18) == {"moyenne": 18.0, "mention": "Très bien"}


def test_note_eliminatoire():
    assert calculer_mention(20, 4)["mention"] == "Ajourné"


def test_note_negative_refusee():
    with pytest.raises(ValueError):
        calculer_mention(-1, 10)
