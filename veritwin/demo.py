"""Mode démonstration : réponses IA préenregistrées.

Utilisé quand aucune clé d'API n'est configurée (ou VERITWIN_FOURNISSEUR=demo), pour
que la plateforme fonctionne hors ligne pendant une soutenance. Les réponses sont
clairement marquées « démo » dans le journal IA.

Le Testeur et le jumeau viennent des fichiers demo.py de chaque exemple ; l'arbitre
et le Docteur sont reconstitués à partir de la description des bugs injectés.
Le mode démo ne fonctionne donc qu'avec les exemples fournis.
"""
import random
import time

from sut import catalogue
from .runner import entrees_texte, executer, identiques


class ErreurDemo(Exception):
    pass


def _pause(a=0.8, b=1.6):
    time.sleep(random.uniform(a, b))


def _verifier(sujet):
    if sujet.demo is None:
        raise ErreurDemo("Le mode démo ne contient des réponses que pour les exemples fournis. "
                         "Configurez Gemini ou Ollama dans le fichier .env pour tester votre propre code.")


def testeur(sujet):
    def repondre():
        _verifier(sujet)
        _pause()
        return sujet.demo.TESTEUR
    return repondre


def jumeau(sujet):
    def repondre():
        _verifier(sujet)
        _pause(1.2, 2.0)
        return {"code": sujet.demo.JUMEAU, "choix": sujet.demo.CHOIX}
    return repondre


def arbitre(sujet, desaccords):
    def repondre():
        _verifier(sujet)
        _pause(1.5, 2.4)
        reference = executer(sujet.reference, sujet, desaccords)
        defauts = []
        for b in sujet.version["bugs"]:
            res = executer(catalogue.source_bugs(sujet.id, [b]), sujet, desaccords)
            ids = [d["id"] for d, x, y in zip(desaccords, res, reference) if not identiques(x, y, sujet.exceptions_prevues)]
            if not ids:
                continue
            info = sujet.bugs[b]
            ex = next(d for d in desaccords if d["id"] == ids[0])
            defauts.append({
                "titre": info["titre"], "regle": info["regle"], "coupable": "programme", "gravite": info["gravite"],
                "explication": info["explication"], "cas": ids,
                "attendu_exemple": f"{ex['jumeau']} ({entrees_texte(ex['entrees'])})", "obtenu_exemple": ex["programme"],
            })
        synthese = (f"{len(defauts)} défaut(s) confirmé(s) dans le programme ; le jumeau est conforme à la spécification."
                    if defauts else "Aucun défaut du programme n'a été confirmé.")
        return {"defauts": defauts, "synthese": synthese}
    return repondre


def docteur(sujet):
    def repondre():
        _verifier(sujet)
        _pause(1.5, 2.4)
        diagnostics = []
        for b in sujet.version["bugs"]:
            info = sujet.bugs[b]
            old, new = info["patch"][-1]
            # ligne du défaut : là où se trouve le code modifié (ou, pour une ligne supprimée, là où elle manque)
            texte, ou = (new, sujet.source) if new.strip() else (old, sujet.reference)
            cible = texte.strip().splitlines()[0].strip()
            ligne = next((i for i, l in enumerate(ou.splitlines(), 1) if cible in l), 0)
            diagnostics.append({"defaut": info["titre"], "ligne": ligne, "erreur": info["erreur"],
                                "defaut_code": info["defaut"], "defaillance": info["defaillance"],
                                "correction": info["correction"]})
        # annuler tous les bugs injectés revient à retrouver la version de référence
        return {"diagnostics": diagnostics, "code_corrige": sujet.reference}
    return repondre
