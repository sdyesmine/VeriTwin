"""Catalogue des fournisseurs d'IA : pour changer de modèle, on modifie seulement le fichier .env.

Exemples dans .env :
    VERITWIN_FOURNISSEUR=gemini            (ou ollama, demo)
    VERITWIN_MODELE=gemini-3.5-flash-lite  (facultatif : sinon le modèle par défaut)
    VERITWIN_MODELE_JUMEAU=ollama:qwen2.5-coder:7b   (facultatif : un modèle par rôle)
"""
import os

from .base import ErreurIA, Fournisseur
from .gemini import FournisseurGemini
from .ollama import FournisseurOllama


class FournisseurDemo(Fournisseur):
    """Réponses préenregistrées : fonctionne sans internet et sans clé."""
    nom = "demo"
    est_demo = True

    def generer(self, systeme, prompt, json_mode=True, images=None):
        raise ErreurIA("Le fournisseur démo ne génère pas de texte : la réponse vient de veritwin/demo.py")

    def description(self):
        return "démo / réponses préenregistrées"


MODELES_PAR_DEFAUT = {
    "gemini": "gemini-3.5-flash-lite",  # cloud (Google) : rapide (~1-3 s), adapté à la démo
    "ollama": "qwen2.5-coder:7b",     # local
    "demo": "réponses préenregistrées",
}
ROLES = ("testeur", "jumeau", "arbitre", "docteur")


def creer(nom, modele=None):
    nom = nom.strip().lower()
    if nom not in MODELES_PAR_DEFAUT:
        raise ErreurIA(f"Fournisseur inconnu : « {nom} ». Choix possibles : {', '.join(MODELES_PAR_DEFAUT)}")
    modele = (modele or "").strip() or MODELES_PAR_DEFAUT[nom]
    if nom == "gemini":
        return FournisseurGemini(modele, os.environ.get("GEMINI_API_KEY", ""))
    if nom == "ollama":
        return FournisseurOllama(modele, os.environ.get("OLLAMA_URL", "http://localhost:11434/v1"))
    return FournisseurDemo(modele)


def nom_par_defaut():
    """Fournisseur choisi dans .env ; sinon Gemini si une clé existe ; sinon le mode démo."""
    choix = os.environ.get("VERITWIN_FOURNISSEUR", "").strip().lower()
    if choix:
        return choix
    if os.environ.get("VERITWIN_MODE", "").lower() == "demo":
        return "demo"
    return "gemini" if os.environ.get("GEMINI_API_KEY") else "demo"


def depuis_config():
    """Construit le fournisseur par défaut et, si demandé, un fournisseur différent par rôle."""
    defaut = creer(nom_par_defaut(), os.environ.get("VERITWIN_MODELE"))
    par_role = {}
    for role in ROLES:
        valeur = os.environ.get(f"VERITWIN_MODELE_{role.upper()}", "").strip()
        if not valeur:
            par_role[role] = defaut
            continue
        nom, _, modele = valeur.partition(":")   # « ollama:qwen2.5-coder:7b » -> ollama + qwen2.5-coder:7b
        par_role[role] = creer(nom, modele or None)
    return defaut, par_role
