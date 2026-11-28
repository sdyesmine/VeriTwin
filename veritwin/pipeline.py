"""Le pipeline VeriTwin : chaque étape produit des événements envoyés en direct à l'interface.

1. Testeur (IA) + hasard (sans IA)      -> cas de test étiquetés par technique du cours
2. Génération du jumeau (IA)             -> implémentation indépendante
3. Exécution différentielle (sans IA)    -> programme vs jumeau sur des centaines de cas
4. Arbitrage (IA)                        -> qui a raison ? regroupement en défauts
5. Docteur Bug (IA)                      -> diagnostic + correctif
   Vérification (sans IA)                -> tests de confirmation et de régression
6. Synthèse                              -> rapport de test
"""
import difflib
import json
import re
import time
from datetime import datetime

from sut import catalogue
from . import config, demo
from . import prompts as P
from .llm import IA
from .testeur import TECHNIQUES, ORDRE, cas_du_testeur, cas_hasard, cas_limites_combinees, fusionner
from .runner import ErreurExecution, executer, executer_tests_manuels, formater, identiques


class ErreurPipeline(Exception):
    pass


def ev(type_, **data):
    data["type"] = type_
    return data


def nettoyer_code(code):
    code = (code or "").strip()
    m = re.search(r"```(?:python)?\s*\n(.*?)```", code, re.S)
    return (m.group(1) if m else code).strip() + "\n"


def echantillonner(desaccords, n=30):
    """Choisit des désaccords variés (une catégorie = vip, lot, tranche de prix, exception)."""
    vus, choix, reste = set(), [], []
    for d in desaccords:
        cat = (d["vip"], d["nb_articles"] >= 10, d["nb_articles"] < 1, int(d["total"] // 25),
               "Error" in d["programme"] + d["jumeau"])
        (reste if cat in vus else choix).append(d)
        vus.add(cat)
    return sorted((choix + reste)[:n], key=lambda d: d["id"])


def calculer_diff(avant, apres):
    lignes = []
    for l in list(difflib.unified_diff(avant.splitlines(), apres.splitlines(), "programme", "corrigé", n=2, lineterm=""))[2:]:
        t = "info" if l.startswith("@@") else {"+": "ajout", "-": "retrait"}.get(l[:1], "contexte")
        lignes.append({"t": t, "texte": l})
    return lignes


class Contexte:
    def __init__(self, analyse, jumeau, choix, cas, res_jumeau):
        self.analyse, self.jumeau, self.choix, self.cas, self.res_jumeau = analyse, jumeau, choix, cas, res_jumeau


def preparer(ia):
    spec = catalogue.SPEC
    # ---- 1. Le Testeur IA conçoit les cas de test (techniques du Ch. IV)
    yield ev("etape", id="testeur", statut="en_cours")
    t = time.time()
    analyse = ia.demander("testeur", "Conception des tests", P.SYSTEME, P.testeur(spec), demo=demo.testeur)
    yield ev("journal", entree=ia.journal[-1])
    yield ev("analyse", data=analyse)
    cas = fusionner([cas_du_testeur(analyse), cas_limites_combinees(analyse), cas_hasard()])
    yield ev("cas_concus", techniques=[
        {**tech, "nb_cas": sum(1 for c in cas if tech["id"] in c["techniques"]),
         "exemples": [c for c in cas if tech["id"] in c["techniques"]][:5]} for tech in TECHNIQUES], total=len(cas))
    yield ev("etape", id="testeur", statut="termine", duree=round(time.time() - t, 1))

    # ---- 2. Le jumeau
    yield ev("etape", id="jumeau", statut="en_cours")
    t = time.time()
    code, choix, erreur, res = None, [], None, None
    for _ in range(2):
        rep = ia.demander("jumeau", "Génération du jumeau", P.SYSTEME, P.jumeau(spec, erreur), demo=demo.jumeau)
        yield ev("journal", entree=ia.journal[-1])
        code, choix = nettoyer_code(rep.get("code", "")), rep.get("choix", [])
        try:
            res = executer(code, cas)
            erreur = None
            break
        except ErreurExecution as e:
            erreur = str(e)
    if erreur:
        raise ErreurPipeline(f"Le jumeau généré par l'IA ne s'exécute pas : {erreur}")
    yield ev("jumeau", code=code, choix=choix)
    yield ev("etape", id="jumeau", statut="termine", duree=round(time.time() - t, 1))
    return Contexte(analyse, code, choix, cas, res)


def verifier_correction(code, ctx, source, ids_a_corriger, ids_accord):
    """Test de confirmation + test de régression (sans IA)."""
    try:
        res = executer(code, ctx.cas)
    except ErreurExecution as e:
        return {"accepte": False, "message": f"Le code corrigé ne s'exécute pas : {e}", "confirmation": [0, len(ids_a_corriger)],
                "regression": [0, len(ids_accord)], "tests_manuels": None}
    par_id = {c["id"]: (r, j) for c, r, j in zip(ctx.cas, res, ctx.res_jumeau)}
    conf_ok = sum(1 for i in ids_a_corriger if identiques(*par_id[i]))
    reg_ko = [i for i in ids_accord if not identiques(*par_id[i])]
    tm = executer_tests_manuels(code)
    accepte = conf_ok == len(ids_a_corriger) and not reg_ko and tm["echecs"] == 0 and tm["total"] > 0
    msgs = []
    if conf_ok < len(ids_a_corriger):
        restants = [i for i in ids_a_corriger if not identiques(*par_id[i])][:5]
        msgs.append(f"{len(ids_a_corriger) - conf_ok} cas défaillants ne sont pas corrigés (ex. cas {restants})")
    if reg_ko:
        msgs.append(f"{len(reg_ko)} cas qui fonctionnaient sont maintenant faux (régression)")
    if tm["echecs"]:
        msgs.append(f"{tm['echecs']} test(s) manuel(s) échouent")
    return {"accepte": accepte, "message": " ; ".join(msgs) or "Toutes les vérifications réussissent.",
            "confirmation": [conf_ok, len(ids_a_corriger)], "regression": [len(ids_accord) - len(reg_ko), len(ids_accord)],
            "tests_manuels": tm}


def verite_terrain(code, cas):
    """Évaluation seulement : compare au code de référence que l'IA n'a jamais vu."""
    try:
        res = executer(code, cas)
    except ErreurExecution:
        return [0, len(cas)]
    ref = executer(catalogue.SOURCE_REFERENCE, cas)
    return [sum(1 for a, b in zip(res, ref) if identiques(a, b)), len(cas)]


def analyser_version(ia, ctx, version, animer=True):
    spec, source = catalogue.SPEC, catalogue.source_version(version["id"])
    debut = time.time()

    # ---- 3. Exécution différentielle
    yield ev("etape", id="execution", statut="en_cours")
    t = time.time()
    yield ev("cas", total=len(ctx.cas))
    res_prog = executer(source, ctx.cas)
    desaccords, lot, nouveaux = [], [], []
    for i, (c, a, b) in enumerate(zip(ctx.cas, res_prog, ctx.res_jumeau)):
        ok = identiques(a, b)
        lot.append({"id": c["id"], "ok": ok})
        if not ok:
            d = {**c, "programme": formater(a), "jumeau": formater(b)}
            desaccords.append(d)
            nouveaux.append(d)
        if len(lot) == 20 or i == len(ctx.cas) - 1:
            yield ev("resultats", lot=lot, desaccords=nouveaux)
            lot, nouveaux = [], []
            if animer:
                time.sleep(0.06)
    tm_avant = executer_tests_manuels(source)
    yield ev("tests_manuels", data=tm_avant)
    yield ev("etape", id="execution", statut="termine", duree=round(time.time() - t, 1))

    # ---- 4. Arbitre
    defauts, synthese = [], ""
    if desaccords:
        yield ev("etape", id="arbitre", statut="en_cours")
        t = time.time()
        ech = echantillonner(desaccords)
        verdict = ia.demander("arbitre", "Arbitrage des désaccords", P.SYSTEME, P.arbitre(spec, source, ctx.jumeau, ech),
                              demo=lambda: demo.arbitre(version, desaccords))
        yield ev("journal", entree=ia.journal[-1])
        ids_valides = {d["id"] for d in desaccords}
        for x in verdict.get("defauts", []):
            cas_ids = [int(s) for s in (str(i).strip().lstrip("#") for i in x.get("cas", []))
                       if s.isdigit() and int(s) in ids_valides]
            defauts.append({
                "titre": x.get("titre", "Défaut"), "regle": x.get("regle", "?"),
                "coupable": x.get("coupable", "programme") if x.get("coupable") in ("programme", "jumeau", "specification") else "programme",
                "gravite": x.get("gravite", "majeure"), "explication": x.get("explication", ""),
                "cas": cas_ids, "attendu_exemple": str(x.get("attendu_exemple", "")), "obtenu_exemple": str(x.get("obtenu_exemple", "")),
            })
        synthese = verdict.get("synthese", "")
        yield ev("verdict", defauts=defauts, synthese=synthese, analyses=len(ech), total=len(desaccords))
        yield ev("etape", id="arbitre", statut="termine", duree=round(time.time() - t, 1))
    else:
        yield ev("etape", id="arbitre", statut="ignore")

    # ---- 5. Docteur Bug
    a_corriger = [d for d in defauts if d["coupable"] == "programme"]
    correction, code_final = None, source
    if a_corriger:
        yield ev("etape", id="docteur", statut="en_cours")
        t = time.time()
        ids_autres = {i for d in defauts if d["coupable"] != "programme" for i in d["cas"]}
        ids_desaccord = {d["id"] for d in desaccords}
        ids_a_corriger = sorted(ids_desaccord - ids_autres)
        ids_accord = [c["id"] for c in ctx.cas if c["id"] not in ids_desaccord]
        exemples = [d for d in desaccords if d["id"] in set(ids_a_corriger)][:12]
        retour, tentatives = None, 0
        for tentatives in (1, 2):
            rep = ia.demander("docteur", "Diagnostic et correction", P.SYSTEME, P.docteur(spec, source, a_corriger, exemples, retour),
                              demo=lambda: demo.docteur(version, source))
            yield ev("journal", entree=ia.journal[-1])
            code = nettoyer_code(rep.get("code_corrige", ""))
            verif = verifier_correction(code, ctx, source, ids_a_corriger, ids_accord)
            if verif["accepte"]:
                break
            retour = verif["message"]
        correction = {"diagnostics": rep.get("diagnostics", []), "diff": calculer_diff(source, code), "code": code,
                      "verification": verif, "tentatives": tentatives}
        if verif["accepte"]:
            code_final = code
        yield ev("correction", **correction)
        yield ev("etape", id="docteur", statut="termine", duree=round(time.time() - t, 1))
    else:
        yield ev("etape", id="docteur", statut="ignore")

    # ---- 6. Synthèse
    techniques_de = {c["id"]: c["techniques"] for c in ctx.cas}
    for d in defauts:
        d["trouve_par"] = sorted({t for i in d["cas"] for t in techniques_de.get(i, [])}, key=ORDRE.index)
    ids_desaccord = {d["id"] for d in desaccords}
    stats_techniques = [{
        **tech,
        "nb_cas": sum(1 for c in ctx.cas if tech["id"] in c["techniques"]),
        "nb_desaccords": sum(1 for c in ctx.cas if tech["id"] in c["techniques"] and c["id"] in ids_desaccord),
    } for tech in TECHNIQUES]
    vt_avant = verite_terrain(source, ctx.cas)
    vt_apres = verite_terrain(code_final, ctx.cas)
    resume = {
        "version": version, "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "mode": ia.fournisseur, "modele": ia.modele, "roles": ia.roles(),
        "nb_cas": len(ctx.cas), "techniques": stats_techniques,
        "nb_desaccords": len(desaccords),
        "defauts": defauts, "synthese_arbitre": synthese,
        "nb_defauts_programme": len(a_corriger),
        "corrige": bool(correction and correction["verification"]["accepte"]),
        "tests_manuels_avant": {k: tm_avant[k] for k in ("total", "reussis", "echecs")},
        "tests_manuels_apres": (correction["verification"]["tests_manuels"] if correction else None),
        "verification": correction["verification"] if correction else None,
        "verite_avant": vt_avant, "verite_apres": vt_apres,
        "bugs_injectes": [{"id": b, **{k: catalogue.BUGS[b][k] for k in ("titre", "regle", "gravite")}} for b in version["bugs"]],
        "appels_ia": len(ia.journal), "duree": round(time.time() - debut, 1),
    }
    yield ev("etape", id="synthese", statut="termine")
    yield ev("synthese", data=resume)
    return resume


def sauvegarder(resume, journal, nom):
    config.RAPPORTS_DIR.mkdir(exist_ok=True)
    f = config.RAPPORTS_DIR / f"{nom}_{datetime.now():%Y%m%d_%H%M%S}.json"
    f.write_text(json.dumps({"resume": resume, "journal": journal}, ensure_ascii=False, indent=2), encoding="utf-8")
    return f.name


def flux_analyse(version_id):
    ia = IA()
    version = catalogue.version(version_id)
    yield ev("debut", version=version, mode=ia.fournisseur, modele=ia.modele, roles=ia.roles(), techniques=TECHNIQUES,
             source=catalogue.source_version(version_id))
    try:
        ctx = yield from preparer(ia)
        resume = yield from analyser_version(ia, ctx, version)
        yield ev("fin", fichier=sauvegarder(resume, ia.journal, f"analyse_{version_id}"))
    except Exception as e:  # noqa: BLE001 - toute erreur est affichée proprement dans l'interface
        yield ev("erreur", message=f"{type(e).__name__} : {e}")


def _filtrer(gen, garder):
    while True:
        try:
            e = next(gen)
        except StopIteration as fin:
            return fin.value
        if e["type"] in garder:
            yield e


def flux_banc():
    """Banc d'évaluation : toutes les versions, tests manuels contre VeriTwin."""
    ia = IA()
    yield ev("debut_banc", mode=ia.fournisseur, modele=ia.modele, roles=ia.roles(), versions=catalogue.VERSIONS, techniques=TECHNIQUES)
    try:
        ctx = yield from _filtrer(preparer(ia), {"etape", "journal"})
        lignes = []
        for v in catalogue.VERSIONS:
            yield ev("banc_version", id=v["id"])
            r = yield from _filtrer(analyser_version(ia, ctx, v, animer=False), {"journal"})
            ligne = {
                "id": v["id"], "nom": v["nom"], "bugs": r["bugs_injectes"],
                "manuels_detecte": r["tests_manuels_avant"]["echecs"] > 0,
                "manuels": r["tests_manuels_avant"],
                "veritwin_detecte": r["nb_defauts_programme"] > 0,
                "techniques": {t["id"]: t["nb_desaccords"] > 0 and r["nb_defauts_programme"] > 0 for t in r["techniques"]},
                "nb_desaccords": r["nb_desaccords"], "nb_defauts": r["nb_defauts_programme"],
                "corrige": r["corrige"], "verite_apres": r["verite_apres"], "duree": r["duree"],
            }
            lignes.append(ligne)
            yield ev("banc_ligne", data=ligne)
        f = sauvegarder({"banc": lignes}, ia.journal, "banc")
        yield ev("fin_banc", fichier=f, appels_ia=len(ia.journal))
    except Exception as e:  # noqa: BLE001
        yield ev("erreur", message=f"{type(e).__name__} : {e}")
