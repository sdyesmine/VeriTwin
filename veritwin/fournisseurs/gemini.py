"""Adaptateur pour l'API Google Gemini."""
import json

from .base import ErreurIA, Fournisseur, post_json


class FournisseurGemini(Fournisseur):
    nom = "gemini"

    def __init__(self, modele, cle_api, delai=300):
        super().__init__(modele)
        self.delai = delai   # les modèles « flash » gratuits peuvent mettre plus d'une minute
        if not cle_api:
            raise ErreurIA("Clé GEMINI_API_KEY manquante dans le fichier .env")
        self.cle_api = cle_api

    def generer(self, systeme, prompt, json_mode=True, images=None):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.modele}:generateContent"
        corps = {
            "systemInstruction": {"parts": [{"text": systeme}]},
            # Gemini est multimodal : il peut « voir » les captures d'écran envoyées avec la consigne
            "contents": [{"role": "user", "parts": [{"text": prompt}] + [
                {"inline_data": {"mime_type": "image/jpeg", "data": img}} for img in (images or [])]}],
            "generationConfig": {"temperature": 0.2},
        }
        if json_mode:
            corps["generationConfig"]["responseMimeType"] = "application/json"
        data = post_json(url, {"x-goog-api-key": self.cle_api}, corps, delai=self.delai)
        try:
            return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError):
            raise ErreurIA("Réponse Gemini inattendue : " + json.dumps(data)[:400]) from None
