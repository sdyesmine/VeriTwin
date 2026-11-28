"""Accès au modèle d'IA (Gemini ou Groq), avec cache et journal de chaque appel.

Chaque appel est enregistré dans le journal (étape, prompt, réponse, durée, source)
pour que le raisonnement de l'IA reste entièrement explicable.
"""
import hashlib
import json
import re
import time
import urllib.error
import urllib.request

from . import config


class ErreurIA(Exception):
    pass


def _post(url, entetes, corps, timeout=120):
    req = urllib.request.Request(
        url, data=json.dumps(corps).encode("utf-8"),
        headers={"Content-Type": "application/json", **entetes}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:600]
        raise ErreurIA(f"HTTP {e.code} : {detail}") from None
    except urllib.error.URLError as e:
        raise ErreurIA(f"Connexion impossible au service d'IA : {e.reason}") from None


def _gemini(systeme, prompt, json_mode):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent"
    corps = {
        "systemInstruction": {"parts": [{"text": systeme}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2},
    }
    if json_mode:
        corps["generationConfig"]["responseMimeType"] = "application/json"
    data = _post(url, {"x-goog-api-key": config.GEMINI_API_KEY}, corps)
    try:
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError):
        raise ErreurIA("Réponse Gemini inattendue : " + json.dumps(data)[:400]) from None


def _groq(systeme, prompt, json_mode):
    corps = {
        "model": config.GROQ_MODEL, "temperature": 0.2,
        "messages": [{"role": "system", "content": systeme}, {"role": "user", "content": prompt}],
    }
    if json_mode:
        corps["response_format"] = {"type": "json_object"}
    data = _post("https://api.groq.com/openai/v1/chat/completions",
                 {"Authorization": f"Bearer {config.GROQ_API_KEY}"}, corps)
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise ErreurIA("Réponse Groq inattendue : " + json.dumps(data)[:400]) from None


def extraire_json(texte):
    t = texte.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        debut, fin = t.find("{"), t.rfind("}")
        if debut != -1 and fin > debut:
            return json.loads(t[debut:fin + 1])
        raise


class IA:
    def __init__(self):
        self.fournisseur = config.fournisseur()
        self.modele = config.modele()
        self.journal = []

    def _appel_direct(self, systeme, prompt, json_mode):
        fn = _gemini if self.fournisseur == "gemini" else _groq
        attentes = [8, 20, 45]
        for i in range(len(attentes) + 1):
            try:
                return fn(systeme, prompt, json_mode)
            except ErreurIA as e:
                temporaire = any(code in str(e) for code in ("HTTP 429", "HTTP 500", "HTTP 503", "HTTP 502"))
                if not temporaire or i == len(attentes):
                    raise
                time.sleep(attentes[i])

    def demander(self, etape, systeme, prompt, demo, json_mode=True):
        """Pose une question à l'IA. `demo` fournit la réponse en mode démonstration."""
        t0 = time.time()
        if self.fournisseur == "demo":
            rep = demo()
            texte = rep if isinstance(rep, str) else json.dumps(rep, ensure_ascii=False, indent=2)
            source = "démo"
        else:
            cle = hashlib.sha256(f"{self.modele}\n{systeme}\n{prompt}".encode("utf-8")).hexdigest()[:24]
            fichier = config.CACHE_DIR / f"{cle}.json"
            if config.UTILISER_CACHE and fichier.exists():
                texte = json.loads(fichier.read_text(encoding="utf-8"))["reponse"]
                source = "cache"
            else:
                texte = self._appel_direct(systeme, prompt, json_mode)
                if json_mode:
                    try:
                        extraire_json(texte)
                    except (json.JSONDecodeError, ValueError):
                        texte = self._appel_direct(
                            systeme, prompt + "\n\nIMPORTANT : réponds uniquement avec un objet JSON valide.", json_mode)
                source = "live"
                config.CACHE_DIR.mkdir(exist_ok=True)
                fichier.write_text(json.dumps({"etape": etape, "reponse": texte}, ensure_ascii=False), encoding="utf-8")

        self.journal.append({
            "n": len(self.journal) + 1, "etape": etape, "source": source, "modele": self.modele,
            "duree": round(time.time() - t0, 2), "systeme": systeme, "prompt": prompt, "reponse": texte,
        })
        if not json_mode:
            return texte
        try:
            return extraire_json(texte)
        except (json.JSONDecodeError, ValueError):
            raise ErreurIA(f"L'IA n'a pas renvoyé de JSON valide à l'étape « {etape} ».") from None
