"""Test d'intégration de l'agent web, avec une IA simulée (« doublure de test »).

La fausse IA répond comme le ferait Gemini : elle propose un plan, puis agit sur la page
piège. On vérifie que l'agent exécute les actions, enregistre les bugs (ceux de l'IA et
ceux détectés automatiquement), classe le scénario et génère un script de test valide.
"""
import ast
import re
import time

import pytest

from conftest import chrome_disponible
from test_web import PAGE_PIEGE
from veritwin.web import agent as module_agent
from veritwin.web.agent import Agent

pytestmark = pytest.mark.skipif(not chrome_disponible(), reason="Chrome n'est pas installé")


def numero(prompt, label):
    return int(re.search(r"\[(\d+)\] [^\n]*« " + re.escape(label) + " »", prompt).group(1))


class FausseIA:
    """Réponses scénarisées, choisies d'après la consigne reçue.
    Comme la vraie IA, chaque appel est noté dans le journal de l'agent."""

    def __init__(self, journal):
        self.appels, self.journal = [], journal

    def __call__(self, etape, prompt, image=None):
        self.appels.append(etape)
        self.journal.append({"n": len(self.journal) + 1, "role": "testeur", "etape": etape, "source": "test",
                             "fournisseur": "faux", "modele": "faux", "duree": 0, "prompt": prompt, "reponse": "{}"})
        return self.repondre(etape, prompt)

    def repondre(self, etape, prompt):
        if etape == "Exploration du site":
            return {"pensee": "La page est simple, je prépare le plan.", "actions": [],
                    "plan": [{"titre": "Commande complète", "objectif": "Commander", "etapes": "Saisir puis valider",
                              "attendu": "Le nom saisi reste affiché", "technique": "parcours nominal",
                              "deja_connecte": False}]}
        if "Saisit" not in prompt:   # premier passage dans le scénario
            return {"pensee": "Je remplis le formulaire.",
                    "actions": [{"type": "fill", "element": numero(prompt, "Prénom"), "texte": "Yesmine"},
                                {"type": "fill", "element": numero(prompt, "Nom"), "texte": "Saied"},
                                {"type": "click", "element": numero(prompt, "Valider")}],
                    "constats": [], "termine": False}
        return {"pensee": "Le nom a disparu : bug.", "actions": [],
                "constats": [{"titre": "Le nom est effacé", "attendu": "Saied", "obtenu": "champ vide", "gravite": "critique"},
                             {"titre": "Le nom est effacé", "attendu": "doublon", "obtenu": "doublon", "gravite": "mineure"}],
                "termine": True, "reussi": False}


@pytest.fixture
def agent(tmp_path, monkeypatch):
    page = tmp_path / "piege.html"
    page.write_text(PAGE_PIEGE, encoding="utf-8")
    a = Agent({"url": page.as_uri(), "consignes": "Tester la commande"})
    fausse = FausseIA(a.ia.journal)
    monkeypatch.setattr(a, "_ia", fausse)
    a.fausse_ia = fausse
    a.nav.demarrer()
    yield a
    a.nav.fermer()


def test_agent_complet_sur_la_page_piege(agent):
    evts = list(agent.explorer()) + list(agent.executer_scenarios())
    synthese = agent.rapport(time.time())

    # le plan est annoncé puis le scénario exécuté et classé en échec
    assert [e for e in evts if e["type"] == "plan"][0]["scenarios"][0]["titre"] == "Commande complète"
    assert agent.scenarios[0]["statut"] == "echec"

    # les actions de l'IA ont bien été faites dans le navigateur
    actions = [e["description"] for e in evts if e["type"] == "action"]
    assert any("Saied" in a for a in actions) and any("Valider" in a for a in actions)

    # bugs : constat de l'IA (sans doublon) + détections automatiques
    titres = [b["titre"] for b in agent.bugs]
    assert titres.count("Le nom est effacé") == 1
    sources = {b["source"] for b in agent.bugs}
    assert sources == {"IA", "automatique"}
    assert any("ne garde pas le texte saisi" in t for t in titres)
    assert all(b["capture"] for b in agent.bugs)            # chaque bug a sa capture d'écran

    # rapport et script de tests
    assert synthese["gravites"]["critique"] >= 1
    code = module_agent.RESULTATS[synthese["id"]]["script"]
    ast.parse(code)
    assert 'page.fill("#nom", "Saied")' in code and "to_have_value" in code


def test_garde_fou_du_nombre_d_appels(agent, monkeypatch):
    monkeypatch.setattr(module_agent, "MAX_APPELS", 0)
    vraie = Agent._ia.__get__(agent)
    with pytest.raises(RuntimeError, match="maximal"):
        vraie("Exploration du site", "consigne")
