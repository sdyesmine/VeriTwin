"""Exécution isolée du code (programme, jumeau, correctif) et des tests manuels.

Le code produit par l'IA est exécuté dans un sous-processus séparé, avec un délai
maximal, pour qu'une erreur ou une boucle infinie ne bloque pas la plateforme.
"""
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ENFANT = Path(__file__).with_name("child_runner.py")
TESTS_MANUELS = Path(__file__).resolve().parent.parent / "sut" / "tests_manuels.py"


class ErreurExecution(Exception):
    pass


def executer(source, cas, delai=30):
    entrees = [{"total": c["total"], "nb_articles": c["nb_articles"], "vip": c["vip"]} for c in cas]
    with tempfile.TemporaryDirectory() as d:
        mod = Path(d) / "module_teste.py"
        mod.write_text(source, encoding="utf-8")
        try:
            p = subprocess.run([sys.executable, "-I", str(ENFANT), str(mod)], input=json.dumps(entrees),
                               capture_output=True, text=True, timeout=delai, cwd=d)
        except subprocess.TimeoutExpired:
            raise ErreurExecution(f"Délai dépassé ({delai} s) : boucle infinie probable.") from None
        if p.returncode != 0:
            raise ErreurExecution(p.stderr.strip()[-800:] or "Le processus d'exécution a échoué.")
        data = json.loads(p.stdout)
        if "erreur_chargement" in data:
            raise ErreurExecution(data["erreur_chargement"])
        return data["resultats"]


def identiques(a, b):
    if "exception" in a or "exception" in b:
        return a.get("exception") == b.get("exception")
    return abs(a["valeur"] - b["valeur"]) < 0.0005


def formater(r):
    if "exception" in r:
        return r["exception"]
    return f"{r['valeur']:.2f} €".replace(".", ",")


def executer_tests_manuels(source):
    with tempfile.TemporaryDirectory() as d:
        mod = Path(d) / "module_teste.py"
        mod.write_text(source, encoding="utf-8")
        rapport = Path(d) / "resultats.xml"
        env = {**os.environ, "VERITWIN_SUT": str(mod), "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            subprocess.run([sys.executable, "-m", "pytest", str(TESTS_MANUELS), "-q", "-p", "no:cacheprovider",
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
