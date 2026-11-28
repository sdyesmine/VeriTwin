"""Mode démonstration : réponses IA préenregistrées.

Utilisé quand aucune clé d'API n'est configurée (ou VERITWIN_MODE=demo), pour que
la plateforme fonctionne hors ligne pendant une soutenance. Les réponses sont
clairement marquées « démo » dans le journal IA.
"""
import random
import time

from sut import catalogue
from .runner import executer, identiques


def _pause(a=0.8, b=1.6):
    time.sleep(random.uniform(a, b))


ANALYSE = {
    "regles": [
        {"id": "R1", "resume": "Rejeter total < 0 ou nb_articles < 1 (ValueError)."},
        {"id": "R2", "resume": "Remise de 10 % si total ≥ 100 €."},
        {"id": "R3", "resume": "VIP : +5 % cumulables (15 % dès 100 €, 5 % en dessous)."},
        {"id": "R4", "resume": "≥ 10 articles : -5 € après les pourcentages, minimum 0 €."},
        {"id": "R5", "resume": "Livraison de 4,90 € si montant remisé < 50 €."},
        {"id": "R6", "resume": "Arrondi au centime le plus proche, 0,005 vers le haut."},
    ],
    "partitions": [
        {"variable": "total", "classe": "total < 0", "valide": False, "representant": "-10"},
        {"variable": "total", "classe": "0 ≤ total < 100 (sans remise de volume)", "valide": True, "representant": "60"},
        {"variable": "total", "classe": "total ≥ 100 (remise 10 %)", "valide": True, "representant": "150"},
        {"variable": "nb_articles", "classe": "nb_articles < 1", "valide": False, "representant": "0"},
        {"variable": "nb_articles", "classe": "1 à 9 articles", "valide": True, "representant": "3"},
        {"variable": "nb_articles", "classe": "≥ 10 articles (remise lot)", "valide": True, "representant": "12"},
        {"variable": "vip", "classe": "client VIP", "valide": True, "representant": "true"},
        {"variable": "vip", "classe": "client standard", "valide": True, "representant": "false"},
    ],
    "valeurs_limites": [
        {"variable": "total", "regle": "R1", "valeurs": [-0.01, 0], "justification": "Frontière entre total invalide et valide."},
        {"variable": "total", "regle": "R2", "valeurs": [99.99, 100], "justification": "Déclenchement de la remise de 10 %."},
        {"variable": "total", "regle": "R5", "valeurs": [49.99, 50], "justification": "Seuil de livraison sans remise."},
        {"variable": "total", "regle": "R4", "valeurs": [0.01, 5], "justification": "Petit panier de 10 articles : le montant ne doit pas devenir négatif."},
        {"variable": "nb_articles", "regle": "R1", "valeurs": [0, 1], "justification": "Frontière article invalide / valide."},
        {"variable": "nb_articles", "regle": "R4", "valeurs": [9, 10], "justification": "Déclenchement de la remise lot."},
    ],
    "valeurs_test": {
        "total": [-0.01, 0, 0.01, 5, 49.99, 50, 99.99, 100, 100.01, 250],
        "nb_articles": [0, 1, 9, 10, 11],
        "vip": [True, False],
    },
    "table_decision": {
        "conditions": ["total >= 100", "client VIP", "nb_articles >= 10"],
        "colonnes": [
            {"valeurs": [False, False, False], "action": "aucune remise"},
            {"valeurs": [False, True, False], "action": "remise 5 % (VIP)"},
            {"valeurs": [False, False, True], "action": "remise lot -5 €"},
            {"valeurs": [False, True, True], "action": "remise 5 % puis -5 €"},
            {"valeurs": [True, False, False], "action": "remise 10 %"},
            {"valeurs": [True, True, False], "action": "remise 15 %"},
            {"valeurs": [True, False, True], "action": "remise 10 % puis -5 €"},
            {"valeurs": [True, True, True], "action": "remise 15 % puis -5 €"},
        ],
    },
    "cas": [
        {"total": -10, "nb_articles": 1, "vip": False, "technique": "partitions", "intention": "Classe invalide : total négatif"},
        {"total": 60, "nb_articles": 0, "vip": False, "technique": "partitions", "intention": "Classe invalide : aucun article"},
        {"total": 60, "nb_articles": 2, "vip": False, "technique": "partitions", "intention": "Panier moyen standard"},
        {"total": 30, "nb_articles": 2, "vip": False, "technique": "partitions", "intention": "Petit panier : livraison payante"},
        {"total": 150, "nb_articles": 3, "vip": False, "technique": "partitions", "intention": "Gros panier : remise 10 %"},
        {"total": 60, "nb_articles": 12, "vip": False, "technique": "partitions", "intention": "Panier en lot"},
        {"total": 80, "nb_articles": 2, "vip": False, "technique": "decision", "intention": "Aucune condition vraie"},
        {"total": 80, "nb_articles": 2, "vip": True, "technique": "decision", "intention": "VIP seul"},
        {"total": 80, "nb_articles": 12, "vip": False, "technique": "decision", "intention": "Lot seul"},
        {"total": 80, "nb_articles": 12, "vip": True, "technique": "decision", "intention": "VIP + lot"},
        {"total": 150, "nb_articles": 2, "vip": False, "technique": "decision", "intention": "Seuil 100 € seul"},
        {"total": 150, "nb_articles": 2, "vip": True, "technique": "decision", "intention": "Seuil 100 € + VIP"},
        {"total": 150, "nb_articles": 12, "vip": False, "technique": "decision", "intention": "Seuil 100 € + lot"},
        {"total": 150, "nb_articles": 12, "vip": True, "technique": "decision", "intention": "Toutes les conditions"},
        {"total": -0.01, "nb_articles": 1, "vip": False, "technique": "erreur", "intention": "Total juste négatif : doit être refusé"},
        {"total": 20, "nb_articles": -3, "vip": False, "technique": "erreur", "intention": "Nombre d'articles négatif"},
        {"total": 0, "nb_articles": 0, "vip": True, "technique": "erreur", "intention": "Tout à zéro"},
        {"total": 0.01, "nb_articles": 10, "vip": False, "technique": "erreur", "intention": "La remise lot rend-elle le prix négatif ?"},
        {"total": 3, "nb_articles": 50, "vip": True, "technique": "erreur", "intention": "Remise lot plus grande que le panier"},
        {"total": 999999.99, "nb_articles": 1, "vip": True, "technique": "erreur", "intention": "Montant énorme"},
        {"total": 52.63, "nb_articles": 3, "vip": True, "technique": "erreur", "intention": "Seuil de livraison évalué avant ou après remise ?"},
        {"total": 10.1, "nb_articles": 1, "vip": True, "technique": "erreur", "intention": "Arrondi : 9,595 € doit donner 9,60 €"},
    ],
    "ambiguites": [
        "R3 : la remise VIP s'applique « au total » ; il faut préciser qu'elle se calcule sur le total initial et non sur le montant déjà remisé.",
        "R1 : un total de 0 € est accepté ; une commande gratuite doit-elle payer la livraison ?",
        "R4 et R5 : si la remise lot ramène le montant à 0 €, la livraison de 4,90 € s'applique-t-elle ? (lecture retenue : oui)",
    ],
}

JUMEAU = '''def calculer_prix(total, nb_articles, vip):
    """Implémentation indépendante écrite à partir de la spécification seule."""
    # R1 : validation des entrées
    if nb_articles < 1 or total < 0:
        raise ValueError("Entrée invalide (R1)")

    # Travail en centimes entiers pour des calculs exacts (R6)
    centimes = round(total * 100)

    # R2 + R3 : les pourcentages s'additionnent
    pourcentage = 0
    if centimes >= 10000:
        pourcentage += 10
    if vip:
        pourcentage += 5

    # Montant exprimé en centièmes de centime (précision exacte)
    montant = centimes * (100 - pourcentage)

    # R4 : remise lot de 5 €, jamais en dessous de 0
    if nb_articles >= 10:
        montant = max(0, montant - 500 * 100)

    # R5 : livraison si le montant remisé est sous 50 €
    if montant < 5000 * 100:
        montant += 490 * 100

    # R6 : arrondi au centime le plus proche (demi vers le haut)
    return ((montant + 50) // 100) / 100
'''


def testeur():
    _pause()
    return ANALYSE


def jumeau():
    _pause(1.2, 2.0)
    return {"code": JUMEAU, "choix": [
        "Calcul en centimes entiers pour garantir l'exactitude demandée par R6.",
        "Les 5 % VIP s'ajoutent au pourcentage de R2 et s'appliquent au total initial.",
        "La livraison s'applique aussi quand la remise lot ramène le montant à 0 €.",
    ]}


def arbitre(version, desaccords):
    _pause(1.5, 2.4)
    cas = [{k: d[k] for k in ("total", "nb_articles", "vip")} for d in desaccords]
    reference = executer(catalogue.source_version("v1.0"), cas)
    defauts = []
    for b in version["bugs"]:
        res = executer(catalogue.source_bugs([b]), cas)
        ids = [d["id"] for d, x, y in zip(desaccords, res, reference) if not identiques(x, y)]
        if not ids:
            continue
        info = catalogue.BUGS[b]
        ex = next(d for d in desaccords if d["id"] == ids[0])
        defauts.append({
            "titre": info["titre"], "regle": info["regle"], "coupable": "programme", "gravite": info["gravite"],
            "explication": info["explication"], "cas": ids,
            "attendu_exemple": f"{ex['jumeau']} (total={ex['total']}, nb_articles={ex['nb_articles']}, vip={ex['vip']})",
            "obtenu_exemple": ex["programme"],
        })
    synthese = (f"{len(defauts)} défaut(s) confirmé(s) dans le programme ; le jumeau est conforme à la spécification."
                if defauts else "Aucun défaut du programme n'a été confirmé.")
    return {"defauts": defauts, "synthese": synthese}


def docteur(version, source):
    _pause(1.5, 2.4)
    code = source
    diagnostics = []
    lignes = source.splitlines()
    for b in version["bugs"]:
        info = catalogue.BUGS[b]
        cible = info["patch"][-1][1].splitlines()[0].strip()
        ligne = next((i for i, l in enumerate(lignes, 1) if cible in l), 0)
        diagnostics.append({"defaut": info["titre"], "ligne": ligne, "erreur": info["erreur"],
                            "defaut_code": info["defaut"], "defaillance": info["defaillance"],
                            "correction": info["correction"]})
        for old, new in info["patch"]:
            code = code.replace(new, old)
    return {"diagnostics": diagnostics, "code_corrige": code}
