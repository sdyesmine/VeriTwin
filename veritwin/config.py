"""Configuration : lue depuis le fichier .env à la racine du projet."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _charger_env():
    f = ROOT / ".env"
    if not f.exists():
        return
    for ligne in f.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, val = ligne.split("=", 1)
        os.environ.setdefault(cle.strip(), val.strip().strip('"').strip("'"))


_charger_env()

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
# VERITWIN_MODE=demo force le mode démonstration (réponses IA préenregistrées)
MODE_FORCE = os.environ.get("VERITWIN_MODE", "").lower()
# Réutiliser les réponses IA déjà obtenues (rend la démo reproductible et hors ligne)
UTILISER_CACHE = os.environ.get("VERITWIN_CACHE", "1") != "0"

CACHE_DIR = ROOT / "cache"
RAPPORTS_DIR = ROOT / "rapports"


def fournisseur():
    if MODE_FORCE == "demo":
        return "demo"
    if GEMINI_API_KEY:
        return "gemini"
    if GROQ_API_KEY:
        return "groq"
    return "demo"


def modele():
    return {"gemini": GEMINI_MODEL, "groq": GROQ_MODEL}.get(fournisseur(), "réponses préenregistrées")
