"""Exécution isolée du code (programme, jumeau, correction) et des tests manuels.

Le code produit par l'IA est exécuté dans un sous-processus séparé, avec un délai
maximal, pour qu'une erreur ou une boucle infinie ne bloque pas la plateforme.
"""
import json
import math
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ENFANT = Path(__file__).with_name("child_runner.py")


class ErreurExecution(Exception):
    pass


def executer(source, sujet, cas, delai=30):
    """Exécute la fonction du sujet, écrite dans `source`, sur chaque cas (entrées dans l'ordre des paramètres)."""
    demande = {"fonction": sujet.fonction, "cas": [[c["entrees"].get(p) for p in sujet.params] for c in cas]}
    with tempfile.TemporaryDirectory() as d:
        mod = Path(d) / "module_teste.py"
        mod.write_text(source, encoding="utf-8")
        try:
            # -I : mode isolé ; -X utf8 : accents corrects sous Windows (Ajourné, Très bien…)
            p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(ENFANT), str(mod)], input=json.dumps(demande),
                               capture_output=True, text=True, encoding="utf-8", timeout=delai, cwd=d)
        except subprocess.TimeoutExpired:
            raise ErreurExecution(f"Délai dépassé ({delai} s) : boucle infinie probable.") from None
        if p.returncode != 0:
            raise ErreurExecution(p.stderr.strip()[-800:] or "Le processus d'exécution a échoué.")
        data = json.loads(p.stdout)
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


def identiques(a, b):
    """Deux résultats sont identiques : même exception, ou même valeur (à 0,0005 près pour les nombres)."""
    if "exception" in a or "exception" in b:
        return a.get("exception") == b.get("exception")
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


def executer_tests_manuels(source, chemin_tests):
    """Lance la suite pytest écrite à la main sur `source`. Renvoie None si le sujet n'en a pas."""
    if chemin_tests is None:
        return None
    with tempfile.TemporaryDirectory() as d:
        mod = Path(d) / "module_teste.py"
        mod.write_text(source, encoding="utf-8")
        rapport = Path(d) / "resultats.xml"
        env = {**os.environ, "VERITWIN_SUT": str(mod), "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            subprocess.run([sys.executable, "-m", "pytest", str(chemin_tests), "-q", "-p", "no:cacheprovider",
                            f"--junitxml={rapport}"], env=env, capture_output=True, text=True, timeout=60, cwd=d)
        except subprocess.TimeoutExpired:
            return {"total": 0, "reussis": 0, "echecs": 0, "details": [], "erreur": "Délai dépassé"}
        if not rapport.exists():
            return {"total": 0, "reussis": 0, "echecs": 0, "details": [], "erreur": "pytest n'a produit aucun résultat"}
        details = []
        for tc in ET.parse(rapport).getroot().iter("testcase"):
            pb = tc.find("failure")
            if pb is None:
                pb = tc.find("error")
            details.append({"nom": tc.get("name"), "ok": pb is None,
                            "message": (pb.get("message") or "")[:200] if pb is not None else ""})
        ok = sum(1 for x in details if x["ok"])
        return {"total": len(details), "reussis": ok, "echecs": len(details) - ok, "details": details}
