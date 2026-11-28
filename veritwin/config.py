"""Configuration : lue depuis le fichier .env à la racine du projet (voir .env.example)."""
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

# Réutiliser les réponses IA déjà obtenues (démo reproductible, et possible hors ligne)
UTILISER_CACHE = os.environ.get("VERITWIN_CACHE", "1") != "0"

CACHE_DIR = ROOT / "cache"
RAPPORTS_DIR = ROOT / "rapports"
