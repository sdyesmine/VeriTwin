"""Le Testeur : choisit les cas de test en appliquant les techniques du cours (Ch. IV).

Le Testeur IA applique quatre techniques ; chaque cas de test est étiqueté avec la
(ou les) technique(s) qui l'ont produit, pour mesurer ensuite quelle technique
trouve quel bug. Le Hasard (sans IA) sert de point de comparaison.
"""
import itertools
import random

TECHNIQUES = [
    {"id": "partitions", "nom": "Partitions d'équivalence", "ia": True,
     "cours": "Ch. IV : techniques boîte noire",
     "principe": "Un cas représentatif par groupe d'entrées qui se comportent pareil (valides et invalides)."},
    {"id": "limites", "nom": "Valeurs limites", "ia": True,
     "cours": "Ch. IV : techniques boîte noire",
     "principe": "Les frontières de chaque règle et leurs voisines directes."},
    {"id": "decision", "nom": "Table de décision", "ia": True,
     "cours": "Ch. IV : techniques boîte noire",
     "principe": "Toutes les combinaisons des conditions (≥ 100 €, VIP, ≥ 10 articles)."},
    {"id": "erreur", "nom": "Estimation d'erreur", "ia": True,
     "cours": "Ch. IV : techniques basées sur l'expérience",
     "principe": "Deviner ce que le développeur a pu oublier : entrées invalides, extrêmes, absurdes."},
    {"id": "hasard", "nom": "Hasard (sans IA)", "ia": False,
     "cours": "Point de comparaison",
     "principe": "Des paniers tirés au hasard, sans aucune réflexion."},
]
PAR_ID = {t["id"]: t for t in TECHNIQUES}
ORDRE = [t["id"] for t in TECHNIQUES]


def _total(v):
    try:
        x = round(float(v), 2)
    except (TypeError, ValueError):
        return None
    return x if abs(x) < 1e9 else None


def _nb(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _vip(v):
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in ("true", "1", "oui", "vrai")


def cas_du_testeur(analyse, maximum=60):
    """Extrait les cas proposés par l'IA, chacun avec sa technique."""
    out = []
    for c in (analyse.get("cas", []) if isinstance(analyse, dict) else [])[:maximum]:
        if not isinstance(c, dict):
            continue
        t, n, tech = _total(c.get("total")), _nb(c.get("nb_articles")), str(c.get("technique", "")).strip().lower()
        if t is None or n is None:
            continue
        tech = next((x for x in ("partitions", "limites", "decision", "erreur") if x in tech), "partitions")
        out.append({"total": t, "nb_articles": n, "vip": _vip(c.get("vip")), "technique": tech,
                    "intention": str(c.get("intention", ""))[:140]})
    return out


def cas_limites_combinees(analyse):
    """Valeurs limites : on croise les valeurs limites de chaque variable (produit cartésien)."""
    vt = analyse.get("valeurs_test", {}) if isinstance(analyse, dict) else {}
    totaux = [t for t in dict.fromkeys(_total(v) for v in vt.get("total", [])) if t is not None][:18]
    nbs = [n for n in dict.fromkeys(_nb(v) for v in vt.get("nb_articles", [])) if n is not None][:7]
    return [{"total": t, "nb_articles": n, "vip": v, "technique": "limites", "intention": "valeurs limites combinées"}
            for t, n, v in itertools.product(totaux, nbs, (False, True))]


def cas_hasard(n=120, graine=2026):
    rng = random.Random(graine)
    out = []
    for _ in range(n):
        t = round(rng.choice([rng.uniform(0, 60), rng.uniform(40, 130), rng.uniform(0, 400)]), 2)
        out.append({"total": t, "nb_articles": rng.choice([0, 1, 1, 2, 3, 5, 9, 10, 11, 12, 15]),
                    "vip": rng.random() < 0.5, "technique": "hasard", "intention": "tirage aléatoire"})
    return out


def fusionner(listes):
    """Fusionne tous les cas ; un cas produit par plusieurs techniques est crédité à chacune."""
    cas, index = [], {}
    for c in (x for liste in listes for x in liste):
        cle = (c["total"], c["nb_articles"], c["vip"])
        if cle in index:
            if c["technique"] not in index[cle]["techniques"]:
                index[cle]["techniques"].append(c["technique"])
            continue
        nouveau = {"id": len(cas) + 1, "total": c["total"], "nb_articles": c["nb_articles"], "vip": c["vip"],
                   "techniques": [c["technique"]], "intention": c.get("intention", "")}
        index[cle] = nouveau
        cas.append(nouveau)
    for c in cas:
        c["techniques"].sort(key=ORDRE.index)
    return cas
