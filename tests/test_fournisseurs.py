"""Tests unitaires : choix du modèle d'IA par configuration."""
import pytest

from veritwin import fournisseurs
from veritwin.fournisseurs import ErreurIA
from veritwin.llm import extraire_json


def test_fournisseur_inconnu():
    with pytest.raises(ErreurIA, match="Choix possibles"):
        fournisseurs.creer("chatgpt")


def test_gemini_sans_cle(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ErreurIA, match="GEMINI_API_KEY"):
        fournisseurs.creer("gemini")


def test_modele_par_defaut():
    assert fournisseurs.creer("ollama").modele == "qwen2.5-coder:7b"
    assert fournisseurs.creer("demo").est_demo


def test_un_modele_par_role(monkeypatch):
    monkeypatch.setenv("VERITWIN_FOURNISSEUR", "demo")
    monkeypatch.setenv("VERITWIN_MODELE_ARBITRE", "ollama:qwen2.5:7b")
    defaut, roles = fournisseurs.depuis_config()
    assert defaut.est_demo
    assert roles["arbitre"].nom == "ollama" and roles["arbitre"].modele == "qwen2.5:7b"
    assert roles["jumeau"] is defaut


@pytest.mark.parametrize("texte", ['{"a": 1}', '```json\n{"a": 1}\n```', 'Voici : {"a": 1} fin'])
def test_extraire_json(texte):
    assert extraire_json(texte) == {"a": 1}
