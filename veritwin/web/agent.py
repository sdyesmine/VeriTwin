"""L'agent de test web : explore le site, planifie des scénarios, les exécute et signale les bugs.

Événements envoyés en direct à l'interface :
  debut, etape, pensee, capture, plan, scenario, action, bug, journal, synthese, fin, erreur
"""
import json
import time
import uuid
from datetime import datetime

from .. import config
from ..llm import IA
from . import prompts_web as P
from . import script
from .navigateur import Navigateur, resumer

MAX_EXPLORATION = 4      # étapes pour découvrir le site
MAX_ETAPES_SCENARIO = 7  # appels à l'IA par scénario
MAX_SCENARIOS = 5
MAX_APPELS = 48          # garde-fou global

# Résultats des dernières analyses (pour télécharger le script de test)
RESULTATS = {}

# genre d'anomalie -> (titre, gravité, comportement attendu)
TITRES_AUTO = {
    "erreur_js": ("Erreur JavaScript sur la page", "majeure", "La page s'exécute sans erreur"),
    "http": ("Erreur HTTP du serveur", "majeure", "Le serveur répond sans erreur"),
    "image": ("Image cassée", "mineure", "L'image s'affiche"),
    "saisie": ("Champ qui ne garde pas le texte saisi", "majeure", "Le champ affiche le texte saisi"),
}


def ev(type_, **data):
    data["type"] = type_
    return data


def _ligne(t):
    return " ".join(str(t or "").split())


def _demo():
    raise RuntimeError("Le test d'un site web nécessite une IA réelle : configurez Gemini dans le fichier .env.")


class Agent:
    def __init__(self, cible):
        self.cible = cible
        self.ia = IA()
        self.nav = Navigateur(cible["url"], visible=cible.get("visible", False))
        self.bugs, self.cles_bugs = [], set()
        self.scenarios = []
        self.connexion = []      # actions de connexion apprises pendant l'exploration, rejouées sans IA
        self.id = uuid.uuid4().hex[:10]

    # ------------------------------------------------------------ outils
    def _ia(self, etape, prompt, image=None):
        if len(self.ia.journal) >= MAX_APPELS:
            raise RuntimeError("Nombre maximal d'appels à l'IA atteint.")
        return self.ia.demander("testeur", etape, P.SYSTEME, prompt, demo=_demo, images=[image or self.nav.capture_ia()])

    def _capture(self, legende):
        return ev("capture", image=self.nav.capture(), url=self.nav.page.url, legende=legende)

    def _bug(self, titre, attendu, obtenu, gravite, scenario, etapes, source):
        cle = _ligne(titre).lower()[:60]
        if not titre or cle in self.cles_bugs:
            return None
        self.cles_bugs.add(cle)
        bug = {"id": len(self.bugs) + 1, "titre": _ligne(titre), "attendu": _ligne(attendu), "obtenu": _ligne(obtenu),
               "gravite": gravite if gravite in ("critique", "majeure", "mineure") else "majeure",
               "scenario": scenario, "etapes": list(etapes), "source": source,
               "url": self.nav.page.url, "capture": self.nav.capture()}
        self.bugs.append(bug)
        return bug

    def _bugs_automatiques(self, scenario, etapes):
        for a in self.nav.anomalies:
            titre, gravite, attendu = TITRES_AUTO.get(a["genre"], ("Anomalie", "majeure", "Aucune anomalie"))
            if a["genre"] == "saisie":                       # « Le champ X ne garde pas… : tapé …, affiché … »
                titre, _, obtenu = a["message"].partition(" : ")
            else:
                obtenu = a["message"]
            bug = self._bug(titre if a["genre"] == "saisie" else f"{titre} : {obtenu[:80]}", attendu, obtenu,
                            gravite, scenario, etapes, "automatique")
            if bug:
                yield ev("bug", bug=bug)
        self.nav.anomalies.clear()

    def _executer_actions(self, actions, historique, enregistrement, scenario_titre):
        for action in (actions or [])[:4]:
            if action.get("type") in ("click", "fill", "select") and action.get("element"):
                try:
                    self.nav.surligner(int(action["element"]))
                except (TypeError, ValueError):
                    pass
            description, trace, erreur = self.nav.executer(action)
            if self.nav.alertes:
                description += f" — le site affiche une alerte : « {self.nav.alertes[-1]} »"
            historique.append(description + (f" — échec : {erreur}" if erreur else ""))
            if trace:
                enregistrement.append(trace)
            yield ev("action", scenario=scenario_titre, description=description, erreur=erreur)
            if erreur:
                break
        self.nav.observer()
        yield self._capture(historique[-1] if historique else "")

    # ------------------------------------------------------------ 1. exploration et plan
    def explorer(self):
        yield ev("etape", id="explorer", statut="en_cours")
        self.nav.nouvelle_session()
        pages, plan, historique, trace = [], None, [], []
        for etape in range(1, MAX_EXPLORATION + 1):
            obs = self.nav.observer()
            if obs["titre"] + " " + obs["url"] not in pages:
                pages.append(obs["titre"] + " " + obs["url"])
            yield self._capture("Découverte du site")
            rep = self._ia("Exploration du site", P.explorer(self.cible, resumer(obs, self.nav.alertes), pages, etape, MAX_EXPLORATION))
            self.nav.alertes.clear()
            yield ev("journal", entree=self.ia.journal[-1])
            yield ev("pensee", texte=_ligne(rep.get("pensee")))
            if rep.get("plan"):
                plan = rep["plan"]
                break
            avant = len(trace)
            yield from self._executer_actions(rep.get("actions"), historique, trace, "Exploration")
            lot = trace[avant:]
            if not self.connexion and self.cible.get("identifiant") and any(
                    t["type"] == "fill" and t.get("valeur") == self.cible["identifiant"] for t in lot):
                self.connexion = [t for t in lot if t.get("selecteur")]
        if not plan:
            raise RuntimeError("L'agent n'a pas réussi à établir un plan de test.")
        self.scenarios = [{"id": i, "titre": _ligne(s.get("titre", f"Scénario {i}")), "objectif": _ligne(s.get("objectif")),
                           "etapes": _ligne(s.get("etapes")), "attendu": _ligne(s.get("attendu")),
                           "technique": _ligne(s.get("technique")), "deja_connecte": s.get("deja_connecte") is not False,
                           "statut": "en_attente", "actions": [], "bugs": []}
                          for i, s in enumerate(plan[:MAX_SCENARIOS], 1)]
        yield ev("plan", scenarios=[{k: s[k] for k in ("id", "titre", "objectif", "attendu", "technique")} for s in self.scenarios])
        yield ev("etape", id="explorer", statut="termine")

    # ------------------------------------------------------------ 2. exécution des scénarios
    def executer_scenarios(self):
        yield ev("etape", id="executer", statut="en_cours")
        for sc in self.scenarios:
            sc["statut"] = "en_cours"
            yield ev("scenario", id=sc["id"], statut="en_cours", titre=sc["titre"])
            self.nav.nouvelle_session()
            historique, reussi = [], None
            if sc["deja_connecte"] and self.connexion and self.nav.rejouer(self.connexion):
                historique.append("Connexion avec les identifiants fournis (rejouée automatiquement)")
                sc["actions"] += self.connexion
                yield ev("action", scenario=sc["titre"], description="Connexion (rejouée automatiquement)", erreur=None)
            self.nav.anomalies.clear()
            for _ in range(MAX_ETAPES_SCENARIO):
                obs = self.nav.observer()
                yield self._capture(historique[-1] if historique else sc["titre"])
                anomalies = list(self.nav.anomalies)
                yield from self._bugs_automatiques(sc["titre"], historique)
                rep = self._ia(f"Scénario {sc['id']} : {sc['titre']}",
                               P.agir(self.cible, sc, sc["id"], len(self.scenarios), historique, resumer(obs, self.nav.alertes),
                                      anomalies, [b["titre"] for b in self.bugs]))
                self.nav.alertes.clear()
                yield ev("journal", entree=self.ia.journal[-1])
                yield ev("pensee", texte=_ligne(rep.get("pensee")))
                for c in rep.get("constats") or []:
                    bug = self._bug(c.get("titre"), c.get("attendu"), c.get("obtenu"), c.get("gravite"), sc["titre"],
                                    historique, "IA")
                    if bug:
                        sc["bugs"].append(bug)
                        yield ev("bug", bug=bug)
                if rep.get("termine"):
                    reussi = bool(rep.get("reussi"))
                    break
                yield from self._executer_actions(rep.get("actions"), historique, sc["actions"], sc["titre"])
            yield from self._bugs_automatiques(sc["titre"], historique)
            sc["bugs"] = [b for b in self.bugs if b["scenario"] == sc["titre"]]
            sc["statut"] = "echec" if sc["bugs"] or reussi is False else ("reussi" if reussi else "incomplet")
            yield ev("scenario", id=sc["id"], statut=sc["statut"], titre=sc["titre"], nb_bugs=len(sc["bugs"]))
        yield ev("etape", id="executer", statut="termine")

    # ------------------------------------------------------------ 3. rapport
    def rapport(self, debut):
        code = script.generer(self.cible["url"], self.scenarios)
        synthese = {
            "id": self.id, "url": self.cible["url"], "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "modele": self.ia.defaut.description(), "duree": round(time.time() - debut),
            "appels_ia": len(self.ia.journal),
            "scenarios": [{k: s[k] for k in ("id", "titre", "attendu", "technique", "statut")} | {"nb_bugs": len(s["bugs"])}
                          for s in self.scenarios],
            "bugs": [{k: v for k, v in b.items() if k != "capture"} for b in self.bugs],
            "gravites": {g: sum(1 for b in self.bugs if b["gravite"] == g) for g in ("critique", "majeure", "mineure")},
            "script_lignes": code.count("\n"),
        }
        RESULTATS[self.id] = {"script": code, "synthese": synthese, "bugs": self.bugs}
        config.RAPPORTS_DIR.mkdir(exist_ok=True)
        (config.RAPPORTS_DIR / f"web_{datetime.now():%Y%m%d_%H%M%S}.json").write_text(
            json.dumps({"synthese": synthese, "journal": self.ia.journal}, ensure_ascii=False, indent=2), encoding="utf-8")
        return synthese


def flux_web(cible):
    agent, debut = None, time.time()
    try:
        agent = Agent(cible)
        yield ev("debut", url=cible["url"], modele=agent.ia.defaut.description(), mode=agent.ia.fournisseur)
        if agent.ia.defaut.est_demo:
            _demo()
        agent.nav.demarrer()
        yield from agent.explorer()
        yield from agent.executer_scenarios()
        yield ev("etape", id="rapport", statut="en_cours")
        yield ev("synthese", data=agent.rapport(debut))
        yield ev("etape", id="rapport", statut="termine")
        yield ev("fin")
    except Exception as e:  # noqa: BLE001 - l'erreur est affichée proprement dans l'interface
        yield ev("erreur", message=f"{e}")
    finally:
        if agent:
            agent.nav.fermer()
