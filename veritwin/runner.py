"""Exécution isolée du code (programme, jumeau, correction).

Le code produit par l'IA est exécuté dans un sous-processus séparé, avec un délai
maximal, pour qu'une erreur ou une boucle infinie ne bloque pas la plateforme.
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ENFANT = Path(__file__).with_name("child_runner.py")


class ErreurExecution(Exception):
    pass


def executer(source, sujet, cas, delai=30, langage=None):
    """Exécute la fonction du sujet, écrite dans `source`, sur chaque cas (entrées dans l'ordre des paramètres).

    `langage` : celui de `source`, par défaut celui du programme testé. Le jumeau est toujours en Python
    (langage="python") : ses résultats sont comparés en JSON à ceux du programme, quel que soit son langage.
    """
    langage = langage or sujet.langage
    if langage != "python":
        from . import langages
        try:
            return langages.executer(source, sujet, cas, delai)
        except langages.ErreurLangage as e:
            raise ErreurExecution(str(e)) from None
    contexte = sujet.contexte if sujet.langage == "python" else None
    demande = {"fonction": sujet.fonction, "cas": [[c["entrees"].get(p) for p in sujet.params] for c in cas],
               "contexte": contexte}
    with tempfile.TemporaryDirectory() as d:
        mod = Path(d) / "module_teste.py"
        mod.write_text(source, encoding="utf-8")
        try:
            # -I : mode isolé ; -X utf8 : accents corrects sous Windows (Ajourné, Très bien…)
            p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(ENFANT), str(mod)], input=json.dumps(demande),
                               capture_output=True, text=True, encoding="utf-8", timeout=delai,
                               cwd=(contexte or {}).get("racine") or d)
        except subprocess.TimeoutExpired:
            raise ErreurExecution(f"Délai dépassé ({delai} s) : boucle infinie probable.") from None
        if p.returncode != 0:
            raise ErreurExecution(p.stderr.strip()[-800:] or "Le processus d'exécution a échoué.")
        # dernière ligne marquée : le module testé peut lui-même écrire sur la sortie standard (print)
        lignes = [l for l in p.stdout.splitlines() if l.startswith("__VERITWIN__")]
        if not lignes:
            raise ErreurExecution(p.stderr.strip()[-800:] or "Le processus d'exécution n'a rien renvoyé.")
        data = json.loads(lignes[-1][len("__VERITWIN__"):])
        if "erreur_chargement" in data:
            raise ErreurExecution(data["erreur_chargement"])
        return data["resultats"]


def _egal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=0, abs_tol=0.0005)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_egal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_egal(a[k], b[k]) for k in a)
    return a == b


def identiques(a, b, exceptions_prevues=None):
    """Deux résultats sont identiques : même exception, ou même valeur (à 0,0005 près pour les nombres).

    Avec `exceptions_prevues` (celles nommées dans le cahier des charges) : deux exceptions qui n'y figurent pas
    sont équivalentes. Les deux versions refusent l'entrée, et le cahier des charges ne dit pas avec quelle erreur.
    """
    if "exception" in a and "exception" in b:
        ea, eb = a["exception"], b["exception"]
        if ea == eb:
            return True
        return exceptions_prevues is not None and ea not in exceptions_prevues and eb not in exceptions_prevues
    if "exception" in a or "exception" in b:
        return False
    return _egal(a["valeur"], b["valeur"])


def afficher(v):
    """Écriture lisible d'une valeur, pour l'interface et pour l'IA."""
    if isinstance(v, bool) or v is None:
        return repr(v)
    if isinstance(v, float):
        if not math.isfinite(v):
            return repr(v)
        return f"{v:.2f}" if abs(v * 100 - round(v * 100)) < 1e-6 else repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list):
        return "[" + ", ".join(afficher(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {afficher(x)}" for k, x in v.items()) + "}"
    return str(v)


def formater(r):
    return r["exception"] if "exception" in r else afficher(r["valeur"])


def entrees_texte(entrees):
    return ", ".join(f"{k}={afficher(v)}" for k, v in entrees.items())
