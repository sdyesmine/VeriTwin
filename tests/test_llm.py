"""Tests de l'accès à l'IA, avec un faux serveur (aucun appel réseau réel)."""
import pytest

from veritwin import config, llm
from veritwin.fournisseurs import ErreurIA, gemini, ollama
from veritwin.fournisseurs.gemini import FournisseurGemini
from veritwin.fournisseurs.ollama import FournisseurOllama


class FauxServeur:
    """Remplace l'appel HTTP : enregistre les requêtes et renvoie des réponses prévues."""

    def __init__(self, *reponses):
        self.reponses, self.requetes = list(reponses), []

    def __call__(self, url, entetes, corps, delai=120):
        self.requetes.append({"url": url, "entetes": entetes, "corps": corps})
        r = self.reponses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def reponse_gemini(texte):
    return {"candidates": [{"content": {"parts": [{"text": texte}]}}]}


class TestGemini:
    def test_requete_avec_capture_et_json(self, monkeypatch):
        serveur = FauxServeur(reponse_gemini('{"ok": true}'))
        monkeypatch.setattr(gemini, "post_json", serveur)
        texte = FournisseurGemini("gemini-test", "CLE").generer("système", "consigne", True, images=["AAAA"])
        assert texte == '{"ok": true}'
        corps = serveur.requetes[0]["corps"]
        assert corps["generationConfig"]["responseMimeType"] == "application/json"
        assert corps["contents"][0]["parts"][1] == {"inline_data": {"mime_type": "image/jpeg", "data": "AAAA"}}
        assert serveur.requetes[0]["entetes"] == {"x-goog-api-key": "CLE"}
        assert "gemini-test:generateContent" in serveur.requetes[0]["url"]

    def test_reponse_inattendue(self, monkeypatch):
        monkeypatch.setattr(gemini, "post_json", FauxServeur({"error": "quota"}))
        with pytest.raises(ErreurIA, match="inattendue"):
            FournisseurGemini("m", "CLE").generer("s", "p")


class TestOllama:
    def test_requete_compatible_openai(self, monkeypatch):
        serveur = FauxServeur({"choices": [{"message": {"content": '{"a": 1}'}}]})
        monkeypatch.setattr(ollama, "post_json", serveur)
        assert FournisseurOllama("qwen").generer("s", "p") == '{"a": 1}'
        assert serveur.requetes[0]["corps"]["response_format"] == {"type": "json_object"}

    @pytest.mark.parametrize("erreur, message", [("Connexion impossible à localhost", "ollama serve"),
                                                 ("HTTP 404 : model not found", "ollama pull")])
    def test_messages_d_erreur_clairs(self, monkeypatch, erreur, message):
        monkeypatch.setattr(ollama, "post_json", FauxServeur(ErreurIA(erreur)))
        with pytest.raises(ErreurIA, match=message):
            FournisseurOllama("qwen").generer("s", "p")


@pytest.fixture
def ia_gemini(monkeypatch, tmp_path):
    """Une IA configurée sur Gemini, avec un cache dans un dossier temporaire."""
    monkeypatch.setenv("VERITWIN_FOURNISSEUR", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "CLE-DE-TEST")
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(config, "UTILISER_CACHE", True)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)      # pas d'attente réelle entre deux essais
    return llm.IA()


class TestIA:
    def test_appel_puis_cache(self, ia_gemini, monkeypatch):
        serveur = FauxServeur(reponse_gemini('{"r": 1}'))
        monkeypatch.setattr(gemini, "post_json", serveur)
        assert ia_gemini.demander("testeur", "Étape", "s", "p", demo=None) == {"r": 1}
        assert ia_gemini.demander("testeur", "Étape", "s", "p", demo=None) == {"r": 1}
        assert len(serveur.requetes) == 1                            # le second appel vient du cache
        assert [j["source"] for j in ia_gemini.journal] == ["live", "cache"]

    def test_nouvel_essai_apres_quota_depasse(self, ia_gemini, monkeypatch):
        serveur = FauxServeur(ErreurIA("HTTP 429 : quota"), reponse_gemini('{"r": 2}'))
        monkeypatch.setattr(gemini, "post_json", serveur)
        assert ia_gemini.demander("arbitre", "Étape", "s", "p2", demo=None) == {"r": 2}
        assert len(serveur.requetes) == 2

    def test_erreur_definitive_non_reessayee(self, ia_gemini, monkeypatch):
        serveur = FauxServeur(ErreurIA("HTTP 400 : requête invalide"))
        monkeypatch.setattr(gemini, "post_json", serveur)
        with pytest.raises(ErreurIA, match="400"):
            ia_gemini.demander("arbitre", "Étape", "s", "p3", demo=None)
        assert len(serveur.requetes) == 1

    def test_json_invalide_redemande(self, ia_gemini, monkeypatch):
        serveur = FauxServeur(reponse_gemini("pas du json"), reponse_gemini('{"ok": 1}'))
        monkeypatch.setattr(gemini, "post_json", serveur)
        assert ia_gemini.demander("docteur", "Étape", "s", "p4", demo=None) == {"ok": 1}
        assert "JSON valide" in serveur.requetes[1]["corps"]["contents"][0]["parts"][0]["text"]

    def test_deux_reponses_mal_formees_puis_valide(self, ia_gemini, monkeypatch):
        serveur = FauxServeur(reponse_gemini("oups"), reponse_gemini("toujours pas"), reponse_gemini('{"ok": 2}'))
        monkeypatch.setattr(gemini, "post_json", serveur)
        assert ia_gemini.demander("testeur", "Étape", "s", "p5", demo=None) == {"ok": 2}
        assert len(serveur.requetes) == 3

    def test_mode_demo(self):
        ia = llm.IA()
        assert ia.demander("testeur", "Étape", "s", "p", demo=lambda: {"demo": True}) == {"demo": True}
        assert ia.journal[0]["source"] == "démo"
