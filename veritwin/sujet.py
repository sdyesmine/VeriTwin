"""Le « sujet » : le programme que VeriTwin doit tester.

Un sujet réunit tout ce dont le pipeline a besoin, quel que soit le programme :
la spécification, le code source, le nom de la fonction et ses paramètres.
Il vient soit d'un exemple fourni (avec bugs connus), soit du code collé par
l'utilisateur.
"""
import ast
import re
from dataclasses import dataclass, field
from types import ModuleType
from typing import Optional


class ErreurSujet(Exception):
    pass


def analyser_signature(source, nom=None):
    """Trouve la fonction à tester et la liste de ses paramètres, en lisant le code (sans l'exécuter)."""
    try:
        arbre = ast.parse(source)
    except SyntaxError as e:
        raise ErreurSujet(f"Le code contient une erreur de syntaxe, ligne {e.lineno} : {e.msg}") from None
    fonctions = [n for n in arbre.body if isinstance(n, ast.FunctionDef)]
    if nom:
        f = next((x for x in fonctions if x.name == nom), None)
        if f is None:
            raise ErreurSujet(f"La fonction « {nom} » est introuvable dans le code.")
    else:
        publiques = [x for x in fonctions if not x.name.startswith("_")]
        if not publiques:
            raise ErreurSujet("Le code ne contient aucune fonction à tester (def ...).")
        f = publiques[0]
    if f.args.vararg or f.args.kwarg:
        raise ErreurSujet("Les fonctions avec *args ou **kwargs ne sont pas prises en charge.")
    params = [a.arg for a in f.args.posonlyargs + f.args.args + f.args.kwonlyargs]
    if not params:
        raise ErreurSujet(f"La fonction « {f.name} » n'a aucun paramètre : il n'y a rien à faire varier.")
    return f.name, params


@dataclass
class Sujet:
    id: str                    # identifiant de l'exemple, ou « perso » pour du code fourni
    nom: str                   # nom affiché
    domaine: str               # ce que fait le programme, en une phrase
    spec: str                  # cahier des charges
    source: str                # code à tester
    fonction: str              # nom de la fonction testée
    params: list               # noms de ses paramètres, dans l'ordre
    version: dict              # {"id", "nom", "desc", "bugs"}
    reference: Optional[str] = None          # version correcte (exemples seulement : évaluation)
    bugs: dict = field(default_factory=dict) # description des bugs injectés (exemples seulement)
    demo: Optional[ModuleType] = None        # réponses du mode démo (exemples seulement)
    contexte: Optional[dict] = None          # projet importé : où et comment exécuter le code (voir veritwin/projet.py)
    langage: str = "python"                  # langage du programme testé (le jumeau, lui, est toujours en Python)
    types: dict = field(default_factory=dict)  # types des paramètres écrits dans le code (Java, C#, TypeScript)

    @property
    def signature(self):
        return f"{self.fonction}({', '.join(self.params)})"

    @property
    def exceptions_prevues(self):
        """Les exceptions nommées dans le cahier des charges (ex. ValueError) : elles seules sont comparées strictement."""
        return frozenset(re.findall(r"([A-Z]\w*(?:Error|Exception))", self.spec or ""))

    def public(self):
        """Ce que l'interface affiche (sans la référence, inconnue de l'IA)."""
        return {"id": self.id, "nom": self.nom, "domaine": self.domaine, "fonction": self.fonction,
                "params": self.params, "signature": self.signature, "version": self.version,
                "source": self.source, "spec": self.spec, "a_reference": self.reference is not None,
                "langage": self.langage}
