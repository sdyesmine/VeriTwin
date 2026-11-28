"""Le Testeur : choisit les cas de test en appliquant les techniques du cours (Ch. IV).

Le Testeur IA applique quatre techniques ; chaque cas de test est étiqueté avec la
(ou les) technique(s) qui l'ont produit, pour mesurer ensuite quelle technique
trouve quel bug. Le Hasard (sans IA) sert de point de comparaison.

Un cas de test = {"id", "entrees": {paramètre: valeur}, "techniques", "intention"}.
"""
import itertools
import json
import math
import random
import string

TECHNIQUES = [
    {"id": "partitions", "nom": "Partitions d'équivalence", "ia": True,
     "cours": "Ch. IV : techniques boîte noire",
     "principe": "Un cas représentatif par groupe d'entrées qui se comportent pareil (valides et invalides)."},
    {"id": "limites", "nom": "Valeurs limites", "ia": True,
     "cours": "Ch. IV : techniques boîte noire",
     "principe": "Les frontières de chaque règle et leurs voisines directes."},
    {"id": "decision", "nom": "Table de décision", "ia": True,
     "cours": "Ch. IV : techniques boîte noire",
     "principe": "Les combinaisons des conditions de la spécification."},
    {"id": "erreur", "nom": "Estimation d'erreur", "ia": True,
     "cours": "Ch. IV : techniques basées sur l'expérience",
     "principe": "Deviner ce que le développeur a pu oublier : entrées invalides, extrêmes, absurdes."},
    {"id": "hasard", "nom": "Hasard (sans IA)", "ia": False,
     "cours": "Point de comparaison",
     "principe": "Des entrées tirées au hasard, sans aucune réflexion."},
]
PAR_ID = {t["id"]: t for t in TECHNIQUES}
ORDRE = [t["id"] for t in TECHNIQUES]
MAX_COMBINAISONS = 200


def _valeur(v):
    """Garde les valeurs JSON simples ; arrondit les décimaux au millième."""
    if isinstance(v, float):
        return round(v, 3)
    return v


def _finie(v):
    """Rejette NaN et l'infini : ils ne sont pas représentables en JSON pour le navigateur."""
    if isinstance(v, float):
        return math.isfinite(v)
    if isinstance(v, list):
        return all(_finie(x) for x in v)
    if isinstance(v, dict):
        return all(_finie(x) for x in v.values())
    return True


def _technique(t):
    t = str(t or "").strip().lower()
    return next((x for x in ("partitions", "limites", "decision", "erreur") if x in t), "partitions")


def cas_du_testeur(analyse, params, maximum=80):
    """Extrait les cas proposés par l'IA, chacun avec sa technique."""
    out = []
    for c in (analyse.get("cas", []) if isinstance(analyse, dict) else [])[:maximum]:
        if not isinstance(c, dict):
            continue
        brut = c.get("entrees") if isinstance(c.get("entrees"), dict) else c
        if not all(p in brut for p in params) or not all(_finie(brut[p]) for p in params):
            continue
        out.append({"entrees": {p: _valeur(brut[p]) for p in params}, "technique": _technique(c.get("technique")),
                    "intention": str(c.get("intention", ""))[:140]})
    return out


def cas_limites_combinees(analyse, params):
    """Valeurs limites : on croise les valeurs limites de chaque paramètre (produit cartésien)."""
    vt = analyse.get("valeurs_test", {}) if isinstance(analyse, dict) else {}
    listes = []
    for p in params:
        valeurs = vt.get(p)
        if not isinstance(valeurs, list) or not valeurs:
            return []
        uniques = []
        for v in valeurs[:20]:
            v = _valeur(v)
            if _finie(v) and v not in uniques:
                uniques.append(v)
        listes.append(uniques)
    combinaisons = list(itertools.product(*listes))
    if len(combinaisons) > MAX_COMBINAISONS:
        combinaisons = random.Random(7).sample(combinaisons, MAX_COMBINAISONS)
    return [{"entrees": dict(zip(params, combo)), "technique": "limites", "intention": "valeurs limites combinées"}
            for combo in combinaisons]


def _generateur(valeurs, rng):
    """Fabrique un tirage au hasard du même type que les valeurs observées pour un paramètre."""
    bools = [v for v in valeurs if isinstance(v, bool)]
    nombres = [v for v in valeurs if isinstance(v, (int, float)) and not isinstance(v, bool)]
    textes = [v for v in valeurs if isinstance(v, str)]
    if textes and len(textes) >= len(nombres):
        lmax = max(len(t) for t in textes) + 4
        alphabet = string.ascii_letters + string.digits + "!#@$%&*-_ "
        return lambda: "".join(rng.choice(alphabet) for _ in range(rng.randint(0, lmax)))
    if nombres:
        lo, hi = min(nombres), max(nombres)
        marge = max(1, (hi - lo) * 0.1)
        if all(isinstance(v, int) for v in nombres):
            return lambda: rng.randint(int(lo - marge), int(hi + marge))
        return lambda: round(rng.uniform(lo - marge, hi + marge), 2)
    if bools:
        return lambda: rng.random() < 0.5
    return lambda: rng.choice(valeurs) if valeurs else None


def cas_hasard(params, cas_connus, n=120, graine=2026):
    """Cas aléatoires, du même type que les cas connus (aucune IA)."""
    rng = random.Random(graine)
    gen = {p: _generateur([c["entrees"][p] for c in cas_connus], rng) for p in params}
    return [{"entrees": {p: gen[p]() for p in params}, "technique": "hasard", "intention": "tirage aléatoire"}
            for _ in range(n)]


def fusionner(listes):
    """Fusionne tous les cas ; un cas produit par plusieurs techniques est crédité à chacune."""
    cas, index = [], {}
    for c in (x for liste in listes for x in liste):
        cle = json.dumps(c["entrees"], sort_keys=True, ensure_ascii=False)
        if cle in index:
            if c["technique"] not in index[cle]["techniques"]:
                index[cle]["techniques"].append(c["technique"])
            continue
        nouveau = {"id": len(cas) + 1, "entrees": c["entrees"], "techniques": [c["technique"]],
                   "intention": c.get("intention", "")}
        index[cle] = nouveau
        cas.append(nouveau)
    for c in cas:
        c["techniques"].sort(key=ORDRE.index)
    return cas


def concevoir(analyse, params):
    """Tous les cas de test : ceux de l'IA, les valeurs limites croisées, puis le hasard."""
    ia = cas_du_testeur(analyse, params) + cas_limites_combinees(analyse, params)
    return fusionner([ia, cas_hasard(params, ia)])
