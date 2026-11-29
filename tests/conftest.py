"""Configuration commune des tests de VeriTwin.

Les tests n'appellent jamais une vraie IA : ils utilisent le mode démo (réponses
préenregistrées) et le cache est désactivé. Ils sont donc rapides, gratuits et
reproductibles.
"""
import os
import shutil
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

# Doit être fixé AVANT l'import de veritwin (la configuration est lue au chargement)
os.environ["VERITWIN_FOURNISSEUR"] = "demo"
os.environ["VERITWIN_CACHE"] = "0"
for cle in [k for k in os.environ if k.startswith("VERITWIN_MODELE")]:
    del os.environ[cle]


@pytest.fixture(autouse=True)
def sans_pause(monkeypatch):
    """Le mode démo simule le temps de réflexion de l'IA : inutile pendant les tests."""
    import veritwin.demo as demo
    monkeypatch.setattr(demo, "_pause", lambda *a, **k: None)


def chrome_disponible():
    return any(shutil.which(n) for n in ("chrome", "google-chrome")) or Path(
        r"C:\Program Files\Google\Chrome\Application\chrome.exe").exists()
