"""Mesures réelles de VeriTwin avec Gemini (expérience reproductible).

Usage :
    python mesures/mesurer.py web     # 3 essais SauceDemo « problem_user » + 2 essais « standard_user »
    python mesures/mesurer.py code    # banc d'évaluation complet du mode code (3 exemples)
    python mesures/mesurer.py reprise # après une coupure réseau : complète les essais web puis le mode code

Le cache est désactivé : chaque essai est indépendant et l'IA réfléchit réellement.
Des pauses séparent les essais pour respecter le quota gratuit de Gemini.
Résultats : mesures/resultats_web.json et mesures/resultats_code.json
"""
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

os.environ["VERITWIN_CACHE"] = "0"
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

PAUSE = 60  # secondes entre deux essais

# Bugs connus de SauceDemo avec le compte « problem_user » (vérité terrain), reconnus par mots-clés
BUGS_CONNUS = {
    "images identiques": ["image"],
    "champ Last Name": ["last name", "nom de famille", "lastname"],
    "tri inopérant": ["tri", "sort"],
    "mauvais produit affiché": ["produit affiché", "mauvais produit", "autre produit", "incohéren", "veste", "détail"],
    "boutons panier défaillants": ["ajout au panier", "add to cart", "remove", "retirer", "supprimer"],
}


def categorie(bug):
    texte = f"{bug['titre']} {bug['obtenu']}".lower()
    for nom, mots in BUGS_CONNUS.items():
        if any(m in texte for m in mots):
            return nom
    return "autre"


def un_essai_web(compte):
    from veritwin.web.agent import flux_web
    cible = {"url": "https://www.saucedemo.com/", "identifiant": compte, "mot_de_passe": "secret_sauce",
             "consignes": "Connexion, catalogue, tri, panier et commande"}
    debut, synthese, erreur = time.time(), None, None
    for e in flux_web(cible):
        if e["type"] == "synthese":
            synthese = e["data"]
        elif e["type"] == "erreur":
            erreur = e["message"]
    if synthese is None:
        return {"compte": compte, "erreur": erreur, "duree": round(time.time() - debut)}
    bugs = [{"titre": b["titre"], "obtenu": b["obtenu"], "gravite": b["gravite"], "source": b["source"],
             "categorie": categorie(b)} for b in synthese["bugs"]]
    return {"compte": compte, "duree": synthese["duree"], "appels_ia": synthese["appels_ia"],
            "scenarios": len(synthese["scenarios"]),
            "scenarios_reussis": sum(1 for s in synthese["scenarios"] if s["statut"] == "reussi"),
            "bugs": bugs, "categories_trouvees": sorted({b["categorie"] for b in bugs} - {"autre"})}


def mesurer_web():
    essais = []
    for i, compte in enumerate(["problem_user"] * 3 + ["standard_user"] * 2):
        if i:
            time.sleep(PAUSE)
        r = un_essai_web(compte)
        essais.append(r)
        print(f"[{datetime.now():%H:%M}] essai {i + 1}/5 {compte} : "
              + (f"ERREUR {r['erreur']}" if "erreur" in r else
                 f"{len(r['bugs'])} bugs, {r['scenarios_reussis']}/{r['scenarios']} scénarios réussis, {r['duree']} s"),
              flush=True)
        sauver("resultats_web.json", essais)
    return essais


def reprendre_web(nb_standard=2):
    """Garde les essais déjà réussis, retire ceux qui ont échoué (coupure réseau) et ajoute des essais « standard_user »."""
    fichier = RACINE / "mesures" / "resultats_web.json"
    essais = [e for e in json.loads(fichier.read_text(encoding="utf-8"))["donnees"] if "erreur" not in e] if fichier.exists() else []
    deja = sum(1 for e in essais if e["compte"] == "standard_user")
    for i in range(max(0, nb_standard - deja)):
        time.sleep(PAUSE)
        r = un_essai_web("standard_user")
        essais.append(r)
        print(f"[{datetime.now():%H:%M}] essai standard_user : "
              + (f"ERREUR {r['erreur']}" if "erreur" in r else f"{len(r['bugs'])} bugs, {r['scenarios_reussis']}/{r['scenarios']} réussis"),
              flush=True)
        sauver("resultats_web.json", essais)
    return essais


def mesurer_code():
    from sut import catalogue
    from veritwin.pipeline import flux_banc
    resultats = {}
    for i, ex in enumerate(catalogue.IDS):
        if i:
            time.sleep(PAUSE)
        lignes, erreur = [], None
        for e in flux_banc(ex):
            if e["type"] == "banc_ligne":
                lignes.append(e["data"])
            elif e["type"] == "erreur":
                erreur = e["message"]
        resultats[ex] = {"lignes": lignes, "erreur": erreur}
        bogues = [l for l in lignes if l["bugs"]]
        print(f"[{datetime.now():%H:%M}] {ex} : VeriTwin {sum(l['veritwin_detecte'] for l in bogues)}/{len(bogues)} détectées, "
              f"{sum(l['corrige'] for l in bogues)} corrigées, "
              f"fausses alertes {sum(l['veritwin_detecte'] for l in lignes if not l['bugs'])}" + (f" | ERREUR {erreur}" if erreur else ""),
              flush=True)
        sauver("resultats_code.json", resultats)
    return resultats


def sauver(nom, donnees):
    (RACINE / "mesures" / nom).write_text(json.dumps({"date": f"{datetime.now():%d/%m/%Y %H:%M}", "donnees": donnees},
                                                     ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    quoi = sys.argv[1] if len(sys.argv) > 1 else "web"
    if quoi in ("web", "tout"):
        mesurer_web()
    if quoi == "tout":
        time.sleep(PAUSE)
    if quoi == "reprise":          # après une coupure réseau : compléter le web, puis le mode code
        reprendre_web()
        time.sleep(PAUSE)
    if quoi in ("code", "tout", "reprise"):
        mesurer_code()
