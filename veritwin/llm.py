"""Point d'entrée unique vers l'IA, quel que soit le modèle utilisé.

Le pipeline appelle `ia.demander(role, ...)`. Cette classe choisit le fournisseur
configuré pour ce rôle, gère le cache, les nouvelles tentatives et le journal.
Chaque appel est enregistré (rôle, modèle, prompt, réponse, durée, source) pour
que le raisonnement de l'IA reste entièrement explicable.
"""
import hashlib
import json
import re
import time

from . import config
from .fournisseurs import ErreurIA, depuis_config

__all__ = ["IA", "ErreurIA", "extraire_json"]


def extraire_json(texte):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", texte.strip())
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        debut, fin = t.find("{"), t.rfind("}")
        if debut != -1 and fin > debut:
            return json.loads(t[debut:fin + 1])
        raise


def _json_valide(texte):
    try:
        extraire_json(texte)
        return True
    except (json.JSONDecodeError, ValueError):
        return False


class IA:
    def __init__(self):
        self.defaut, self.par_role = depuis_config()
        self.fournisseur = self.defaut.nom
        self.modele = self.defaut.modele
        self.journal = []

    def roles(self):
        """Quel modèle joue quel rôle (affiché dans l'interface et le rapport)."""
        return {role: f.description() for role, f in self.par_role.items()}

    def _avec_tentatives(self, f, systeme, prompt, json_mode, images=None):
        attentes = [8, 20, 45]
        for i in range(len(attentes) + 1):
            try:
                return f.generer(systeme, prompt, json_mode, images)
            except ErreurIA as e:
                temporaire = any(f"HTTP {c}" in str(e) for c in (429, 500, 502, 503))
                if not temporaire or i == len(attentes):
                    raise
                time.sleep(attentes[i])

    def demander(self, role, etape, systeme, prompt, demo, json_mode=True, images=None):
        """Pose une question au modèle chargé de `role`. `demo` fournit la réponse en mode démonstration.
        `images` : captures d'écran JPEG (base64) que le modèle peut regarder."""
        f = self.par_role.get(role, self.defaut)
        t0 = time.time()
        if f.est_demo:
            rep = demo()
            texte = rep if isinstance(rep, str) else json.dumps(rep, ensure_ascii=False, indent=2)
            source = "démo"
        else:
            cle = hashlib.sha256(f"{f.nom}\n{f.modele}\n{systeme}\n{prompt}".encode("utf-8")).hexdigest()[:24]
            fichier = config.CACHE_DIR / f"{cle}.json"
            if config.UTILISER_CACHE and fichier.exists():
                texte = json.loads(fichier.read_text(encoding="utf-8"))["reponse"]
                source = "cache"
            else:
                texte = self._avec_tentatives(f, systeme, prompt, json_mode, images)
                # Réponse mal formée : jusqu'à deux nouveaux essais, en rappelant le format attendu
                for _ in range(2):
                    if not json_mode or _json_valide(texte):
                        break
                    texte = self._avec_tentatives(
                        f, systeme, prompt + "\n\nIMPORTANT : réponds uniquement avec un objet JSON valide.", json_mode, images)
                source = "live"
                config.CACHE_DIR.mkdir(exist_ok=True)
                fichier.write_text(json.dumps({"role": role, "etape": etape, "fournisseur": f.nom, "modele": f.modele,
                                               "reponse": texte}, ensure_ascii=False), encoding="utf-8")

        self.journal.append({
            "n": len(self.journal) + 1, "role": role, "etape": etape, "source": source,
            "fournisseur": f.nom, "modele": f.modele, "duree": round(time.time() - t0, 2),
            "systeme": systeme, "prompt": prompt, "reponse": texte,
        })
        if not json_mode:
            return texte
        try:
            return extraire_json(texte)
        except (json.JSONDecodeError, ValueError):
            raise ErreurIA(f"Le modèle {f.description()} n'a pas renvoyé de JSON valide (étape « {etape} »).") from None
