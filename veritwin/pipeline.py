"""Le pipeline VeriTwin : chaque étape produit des événements envoyés en direct à l'interface.

Il fonctionne pour n'importe quel « sujet » (une fonction Python et sa spécification).

1. Testeur (IA) + hasard (sans IA)      -> cas de test étiquetés par technique du cours
2. Génération du jumeau (IA)             -> implémentation indépendante
3. Exécution différentielle (sans IA)    -> programme vs jumeau sur des centaines de cas
4. Arbitrage (IA)                        -> qui a raison ? regroupement en défauts
5. Docteur Bug (IA)                      -> diagnostic + correction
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
from .runner import ErreurExecution, executer, formater, identiques
from .testeur import ORDRE, TECHNIQUES, concevoir


class ErreurPipeline(Exception):
    pass


def ev(type_, **data):
    data["type"] = type_
    return data


def nettoyer_code(code):
    code = (code or "").strip()
    m = re.search(r"```[\w#+-]*[ \t]*\n(.*?)```", code, re.S)
    return (m.group(1) if m else code).strip() + "\n"


def echantillonner(desaccords, n=30):
    """Choisit des désaccords variés à montrer à l'arbitre (une catégorie = technique + forme des résultats)."""
    vus, choix, reste = set(), [], []
    for d in desaccords:
        cat = (tuple(d["techniques"]), "Error" in d["programme"], "Error" in d["jumeau"], d["programme"][:3])
        (reste if cat in vus else choix).append(d)
        vus.add(cat)
    return sorted((choix + reste)[:n], key=lambda d: d["id"])


def calculer_diff(avant, apres):
    lignes = []
    for l in list(difflib.unified_diff(avant.splitlines(), apres.splitlines(), "programme", "corrigé", n=2, lineterm=""))[2:]:
        t = "info" if l.startswith("@@") else {"+": "ajout", "-": "retrait"}.get(l[:1], "contexte")
        lignes.append({"t": t, "texte": l})
    return lignes


NB_ARBITRES = 3   # vote majoritaire : une erreur isolée d'un arbitre est écartée par les deux autres


def _regle(r):
    """« R2, R3 » ou « r2 » -> « R2 » : on garde la première règle citée."""
    m = re.search(r"R\s*(\d+)", str(r or ""), re.I)
    return f"R{m.group(1)}" if m else "?"


def normaliser_verdict(rep, ids_valides):
    """Remet la réponse d'un arbitre dans une forme sûre (l'IA peut renvoyer une liste, des numéros en texte…)."""
    if isinstance(rep, list):
        rep = rep[0] if rep and isinstance(rep[0], dict) else {"defauts": rep}
    defauts = []
    for x in rep.get("defauts", []) if isinstance(rep, dict) else []:
        if not isinstance(x, dict):
            continue
        cas_ids = [int(s) for s in (str(i).strip().lstrip("#") for i in x.get("cas", []))
                   if s.isdigit() and int(s) in ids_valides]
        defauts.append({
            "titre": x.get("titre", "Défaut"), "regle": _regle(x.get("regle")),
            "coupable": x.get("coupable") if x.get("coupable") in ("programme", "jumeau", "specification") else "programme",
            "gravite": x.get("gravite") if x.get("gravite") in ("critique", "majeure", "mineure") else "majeure",
            "explication": x.get("explication", ""), "cas": cas_ids,
            "attendu_exemple": str(x.get("attendu_exemple", "")), "obtenu_exemple": str(x.get("obtenu_exemple", "")),
        })
    return {"defauts": defauts, "synthese": rep.get("synthese", "") if isinstance(rep, dict) else ""}


def voter(verdicts):
    """Garde, pour chaque règle, le coupable désigné par la majorité des arbitres.

    Les défauts d'une même règle et d'un même coupable sont regroupés (pas de doublon) ;
    un avis minoritaire (par exemple un seul arbitre qui accuse le jumeau) est écarté.
    """
    majorite = len(verdicts) // 2 + 1
    groupes = {}
    for v in verdicts:
        vus = set()
        for d in v["defauts"]:
            cle = (d["regle"], d["coupable"])
            g = groupes.setdefault(cle, {"votes": 0, "defauts": []})
            if cle not in vus:          # un arbitre ne vote qu'une fois par (règle, coupable)
                g["votes"] += 1
                vus.add(cle)
            g["defauts"].append(d)
    retenus = []
    for (regle, coupable), g in groupes.items():
        if g["votes"] < majorite:
            continue
        # sur une même règle, le programme et le jumeau ne peuvent pas être coupables à la fois :
        # on garde le plus voté (en cas d'égalité, le programme)
        rival = groupes.get((regle, "jumeau" if coupable == "programme" else "programme"))
        if coupable == "jumeau" and rival and rival["votes"] >= g["votes"]:
            continue
        if coupable == "programme" and rival and rival["votes"] > g["votes"]:
            continue
        premier = g["defauts"][0]
        retenus.append({**premier, "cas": sorted({i for d in g["defauts"] for i in d["cas"]}),
                        "votes": f"{g['votes']}/{len(verdicts)}"})
    ordre = {"programme": 0, "specification": 1, "jumeau": 2}
    return sorted(retenus, key=lambda d: (ordre[d["coupable"]], d["regle"]))


class Contexte:
    """Ce qui est commun à toutes les versions d'un même programme : cas de test et jumeau."""

    def __init__(self, analyse, jumeau, choix, cas, res_jumeau):
        self.analyse, self.jumeau, self.choix, self.cas, self.res_jumeau = analyse, jumeau, choix, cas, res_jumeau


def preparer(ia, sujet):
    # ---- 1. Le Testeur IA conçoit les cas de test (techniques du Ch. IV)
    yield ev("etape", id="testeur", statut="en_cours")
    t = time.time()
    analyse = ia.demander("testeur", "Conception des tests", P.SYSTEME, P.testeur(sujet), demo=demo.testeur(sujet))
    yield ev("journal", entree=ia.journal[-1])
    yield ev("analyse", data=analyse)
    cas = concevoir(analyse, sujet.params)
    if not cas:
        raise ErreurPipeline("Le Testeur n'a produit aucun cas de test exploitable.")
    yield ev("cas_concus", total=len(cas), techniques=[
        {**tech, "nb_cas": sum(1 for c in cas if tech["id"] in c["techniques"]),
         "exemples": [c for c in cas if tech["id"] in c["techniques"]][:5]} for tech in TECHNIQUES])
    yield ev("etape", id="testeur", statut="termine", duree=round(time.time() - t, 1))

    # ---- 2. Le jumeau
    yield ev("etape", id="jumeau", statut="en_cours")
    t = time.time()
    code, choix, erreur, res = None, [], None, None
    for _ in range(2):
        rep = ia.demander("jumeau", "Génération du jumeau", P.SYSTEME, P.jumeau(sujet, erreur), demo=demo.jumeau(sujet))
        yield ev("journal", entree=ia.journal[-1])
        code, choix = nettoyer_code(rep.get("code", "")), rep.get("choix", [])
        try:
            res = executer(code, sujet, cas, langage="python")   # le jumeau est toujours écrit en Python
            erreur = None
            break
        except ErreurExecution as e:
            erreur = str(e)
    if erreur:
        raise ErreurPipeline(f"Le jumeau généré par l'IA ne s'exécute pas : {erreur}")
    yield ev("jumeau", code=code, choix=choix)
    yield ev("etape", id="jumeau", statut="termine", duree=round(time.time() - t, 1))
    return Contexte(analyse, code, choix, cas, res)


def verifier_correction(code, ctx, sujet, ids_a_corriger, ids_accord):
    """Test de confirmation + test de régression (sans IA)."""
    try:
        res = executer(code, sujet, ctx.cas)
    except ErreurExecution as e:
        return {"accepte": False, "message": f"Le code corrigé ne s'exécute pas : {e}", "confirmation": [0, len(ids_a_corriger)],
                "regression": [0, len(ids_accord)]}
    par_id = {c["id"]: (r, j) for c, r, j in zip(ctx.cas, res, ctx.res_jumeau)}
    conf_ok = sum(1 for i in ids_a_corriger if identiques(*par_id[i], sujet.exceptions_prevues))
    reg_ko = [i for i in ids_accord if not identiques(*par_id[i], sujet.exceptions_prevues)]
    accepte = conf_ok == len(ids_a_corriger) and not reg_ko
    msgs = []
    if conf_ok < len(ids_a_corriger):
        restants = [i for i in ids_a_corriger if not identiques(*par_id[i], sujet.exceptions_prevues)][:5]
        msgs.append(f"{len(ids_a_corriger) - conf_ok} cas défaillants ne sont pas corrigés (ex. cas {restants})")
    if reg_ko:
        msgs.append(f"{len(reg_ko)} cas qui fonctionnaient sont maintenant faux (régression)")
    return {"accepte": accepte, "message": " ; ".join(msgs) or "Toutes les vérifications réussissent.",
            "confirmation": [conf_ok, len(ids_a_corriger)], "regression": [len(ids_accord) - len(reg_ko), len(ids_accord)]}


def verite_terrain(code, sujet, cas):
    """Évaluation seulement : compare au code de référence, que l'IA n'a jamais vu. None sans référence."""
    if sujet.reference is None:
        return None
    try:
        res = executer(code, sujet, cas)
    except ErreurExecution:
        return [0, len(cas)]
    ref = executer(sujet.reference, sujet, cas)
    return [sum(1 for a, b in zip(res, ref) if identiques(a, b, sujet.exceptions_prevues)), len(cas)]


def analyser_version(ia, ctx, sujet, animer=True):
    debut = time.time()

    # ---- 3. Exécution différentielle
    yield ev("etape", id="execution", statut="en_cours")
    t = time.time()
    yield ev("cas", total=len(ctx.cas), liste=[{k: c[k] for k in ("id", "entrees", "techniques")} for c in ctx.cas])
    try:
        res_prog = executer(sujet.source, sujet, ctx.cas)
    except ErreurExecution as e:
        raise ErreurPipeline(f"Le programme à tester ne s'exécute pas : {e}") from None
    desaccords, lot, nouveaux = [], [], []
    for i, (c, a, b) in enumerate(zip(ctx.cas, res_prog, ctx.res_jumeau)):
        ok = identiques(a, b, sujet.exceptions_prevues)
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
    yield ev("etape", id="execution", statut="termine", duree=round(time.time() - t, 1))

    # ---- 4. Arbitre
    defauts, synthese = [], ""
    if desaccords:
        yield ev("etape", id="arbitre", statut="en_cours")
        t = time.time()
        ech = echantillonner(desaccords)
        ids_valides = {d["id"] for d in desaccords}
        # Vote : plusieurs arbitres indépendants (une seule fois en mode démo, dont la réponse est fixe)
        votants = 1 if ia.par_role.get("arbitre", ia.defaut).est_demo else NB_ARBITRES
        verdicts = []
        for n in range(1, votants + 1):
            rep = ia.demander("arbitre", f"Arbitrage des désaccords (arbitre {n}/{votants})", P.SYSTEME,
                              P.arbitre(sujet, ctx.jumeau, ech, n), demo=demo.arbitre(sujet, desaccords))
            yield ev("journal", entree=ia.journal[-1])
            verdicts.append(normaliser_verdict(rep, ids_valides))
        defauts = voter(verdicts)
        synthese = (f"{votants} arbitres indépendants ont voté ; seuls les défauts retenus par la majorité sont gardés."
                    if votants > 1 else verdicts[0]["synthese"])
        yield ev("verdict", defauts=defauts, synthese=synthese, analyses=len(ech), total=len(desaccords))
        yield ev("etape", id="arbitre", statut="termine", duree=round(time.time() - t, 1))
    else:
        yield ev("etape", id="arbitre", statut="ignore")

    # ---- 5. Docteur Bug
    a_corriger = [d for d in defauts if d["coupable"] == "programme"]
    correction, code_final = None, sujet.source
    if a_corriger:
        yield ev("etape", id="docteur", statut="en_cours")
        t = time.time()
        ids_desaccord = {d["id"] for d in desaccords}
        # Test de confirmation : uniquement les cas que les arbitres ont jugés comme des défauts du programme.
        # (Les désaccords non examinés peuvent venir d'une erreur du jumeau : on ne les impose pas.)
        ids_a_corriger = sorted({i for d in a_corriger for i in d["cas"]})
        if not ids_a_corriger:   # l'arbitre n'a cité aucun cas : on reprend tous les désaccords non attribués ailleurs
            ids_autres = {i for d in defauts if d["coupable"] != "programme" for i in d["cas"]}
            ids_a_corriger = sorted(ids_desaccord - ids_autres)
        ids_accord = [c["id"] for c in ctx.cas if c["id"] not in ids_desaccord]
        exemples = [d for d in desaccords if d["id"] in set(ids_a_corriger)][:12]
        retour, tentatives = None, 0
        for tentatives in (1, 2):
            rep = ia.demander("docteur", "Diagnostic et correction", P.SYSTEME, P.docteur(sujet, a_corriger, exemples, retour),
                              demo=demo.docteur(sujet))
            yield ev("journal", entree=ia.journal[-1])
            code = nettoyer_code(rep.get("code_corrige", ""))
            verif = verifier_correction(code, ctx, sujet, ids_a_corriger, ids_accord)
            if verif["accepte"]:
                break
            retour = verif["message"]
        correction = {"diagnostics": rep.get("diagnostics", []), "diff": calculer_diff(sujet.source, code), "code": code,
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
        d["trouve_par"] = sorted({tq for i in d["cas"] for tq in techniques_de.get(i, [])}, key=ORDRE.index)
    ids_desaccord = {d["id"] for d in desaccords}
    stats_techniques = [{
        **tech,
        "nb_cas": sum(1 for c in ctx.cas if tech["id"] in c["techniques"]),
        "nb_desaccords": sum(1 for c in ctx.cas if tech["id"] in c["techniques"] and c["id"] in ids_desaccord),
    } for tech in TECHNIQUES]
    resume = {
        "sujet": {k: v for k, v in sujet.public().items() if k not in ("source", "spec")},
        "version": sujet.version, "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "mode": ia.fournisseur, "modele": ia.modele, "roles": ia.roles(),
        "nb_cas": len(ctx.cas), "techniques": stats_techniques,
        "nb_desaccords": len(desaccords),
        "defauts": defauts, "synthese_arbitre": synthese,
        "nb_defauts_programme": len(a_corriger),
        "corrige": bool(correction and correction["verification"]["accepte"]),
        "verification": correction["verification"] if correction else None,
        "verite_avant": verite_terrain(sujet.source, sujet, ctx.cas),
        "verite_apres": verite_terrain(code_final, sujet, ctx.cas),
        "bugs_injectes": [{"id": b, **{k: sujet.bugs[b][k] for k in ("titre", "regle", "gravite")}} for b in sujet.version["bugs"]],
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


def flux_analyse(fabriquer_sujet):
    """Analyse complète d'un sujet. `fabriquer_sujet` est appelé ici pour que ses erreurs s'affichent proprement."""
    try:
        ia = IA()
        sujet = fabriquer_sujet()
        yield ev("debut", sujet=sujet.public(), version=sujet.version, mode=ia.fournisseur, modele=ia.modele,
                 roles=ia.roles(), techniques=TECHNIQUES, source=sujet.source)
        ctx = yield from preparer(ia, sujet)
        resume = yield from analyser_version(ia, ctx, sujet)
        yield ev("fin", fichier=sauvegarder(resume, ia.journal, f"analyse_{sujet.id}_{sujet.version['id']}"))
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


def flux_banc(ex_id):
    """Banc d'évaluation d'un exemple : toutes ses versions, dont certaines avec des bugs cachés."""
    try:
        ia = IA()
        ex = catalogue.exemple(ex_id)
        yield ev("debut_banc", exemple=ex_id, nom=ex.NOM, mode=ia.fournisseur, modele=ia.modele, roles=ia.roles(),
                 versions=ex.VERSIONS, techniques=TECHNIQUES)
        ctx = yield from _filtrer(preparer(ia, catalogue.sujet_exemple(ex_id, ex.VERSIONS[0]["id"])), {"etape", "journal"})
        lignes = []
        for v in ex.VERSIONS:
            yield ev("banc_version", id=v["id"])
            sujet = catalogue.sujet_exemple(ex_id, v["id"])
            r = yield from _filtrer(analyser_version(ia, ctx, sujet, animer=False), {"journal"})
            ligne = {
                "id": v["id"], "nom": v["nom"], "bugs": r["bugs_injectes"],
                "veritwin_detecte": r["nb_defauts_programme"] > 0,
                "techniques": {t["id"]: t["nb_desaccords"] > 0 and r["nb_defauts_programme"] > 0 for t in r["techniques"]},
                "nb_desaccords": r["nb_desaccords"], "nb_defauts": r["nb_defauts_programme"],
                # « corrigé » = le code final est identique à la version correcte sur tous les cas
                "corrige": bool(r["corrige"] and r["verite_apres"] and r["verite_apres"][0] == r["verite_apres"][1]),
                "verite_apres": r["verite_apres"], "duree": r["duree"],
            }
            lignes.append(ligne)
            yield ev("banc_ligne", data=ligne)
        f = sauvegarder({"exemple": ex_id, "banc": lignes}, ia.journal, f"banc_{ex_id}")
        yield ev("fin_banc", fichier=f, appels_ia=len(ia.journal))
    except Exception as e:  # noqa: BLE001
        yield ev("erreur", message=f"{type(e).__name__} : {e}")
