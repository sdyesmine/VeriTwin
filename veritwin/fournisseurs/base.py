"""L'interface commune (la « prise ») que tous les fournisseurs d'IA respectent.

Le reste de VeriTwin ne connaît que cette interface : il appelle `generer(...)`
et reçoit du texte, sans savoir quelle IA a répondu.
"""
import json
import urllib.error
import urllib.request


class ErreurIA(Exception):
    pass


class Fournisseur:
    """Classe de base : chaque adaptateur (Gemini, Ollama, démo) en hérite."""

    nom = "base"
    est_demo = False

    def __init__(self, modele):
        self.modele = modele

    def generer(self, systeme, prompt, json_mode=True, images=None):
        """Envoie une consigne (et éventuellement des captures JPEG en base64) et renvoie la réponse (texte brut)."""
        raise NotImplementedError

    def description(self):
        return f"{self.nom} / {self.modele}"


def post_json(url, entetes, corps, delai=120):
    """Requête HTTP POST en JSON (bibliothèque standard uniquement)."""
    req = urllib.request.Request(
        url, data=json.dumps(corps).encode("utf-8"),
        headers={"Content-Type": "application/json", **entetes}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=delai) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:600]
        raise ErreurIA(f"HTTP {e.code} : {detail}") from None
    except urllib.error.URLError as e:
        raise ErreurIA(f"Connexion impossible à {url.split('/')[2]} : {e.reason}") from None
    except TimeoutError:
        raise ErreurIA(f"Le modèle n'a pas répondu en {delai} s.") from None
