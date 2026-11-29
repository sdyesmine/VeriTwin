"""Adaptateur pour Ollama : des modèles d'IA qui tournent en local, sur le PC."""
import json

from .base import ErreurIA, Fournisseur, post_json


class FournisseurOllama(Fournisseur):
    nom = "ollama"

    def __init__(self, modele, url_base="http://localhost:11434/v1", delai=600):
        super().__init__(modele)
        self.url_base = url_base.rstrip("/")
        self.delai = delai   # un modèle local est plus lent qu'un modèle cloud

    def generer(self, systeme, prompt, json_mode=True, images=None):   # images ignorées
        corps = {
            "model": self.modele, "temperature": 0.2,
            "messages": [{"role": "system", "content": systeme}, {"role": "user", "content": prompt}],
        }
        if json_mode:
            corps["response_format"] = {"type": "json_object"}
        try:
            data = post_json(f"{self.url_base}/chat/completions", {}, corps, delai=self.delai)
        except ErreurIA as e:
            if "Connexion impossible" in str(e):
                raise ErreurIA("Ollama ne répond pas : est-il installé et lancé ? (commande : ollama serve)") from None
            if "HTTP 404" in str(e):
                raise ErreurIA(f"Modèle « {self.modele} » absent : le télécharger avec  ollama pull {self.modele}") from None
            raise
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError):
            raise ErreurIA("Réponse Ollama inattendue : " + json.dumps(data)[:400]) from None
