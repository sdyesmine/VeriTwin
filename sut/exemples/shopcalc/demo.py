"""Réponses préenregistrées du mode démo pour ShopCalc."""

TESTEUR = {
    "regles": [
        {"id": "R1", "resume": "Rejeter total < 0 ou nb_articles < 1 (ValueError)."},
        {"id": "R2", "resume": "Remise de 10 % si total ≥ 100 €."},
        {"id": "R3", "resume": "VIP : +5 % cumulables (15 % dès 100 €, 5 % en dessous)."},
        {"id": "R4", "resume": "≥ 10 articles : -5 € après les pourcentages, minimum 0 €."},
        {"id": "R5", "resume": "Livraison de 4,90 € si montant remisé < 50 €."},
        {"id": "R6", "resume": "Arrondi au centime le plus proche, 0,005 vers le haut."},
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
        {"entrees": {"total": -10, "nb_articles": 1, "vip": False}, "technique": "partitions", "intention": "Classe invalide : total négatif"},
        {"entrees": {"total": 60, "nb_articles": 0, "vip": False}, "technique": "partitions", "intention": "Classe invalide : aucun article"},
        {"entrees": {"total": 60, "nb_articles": 2, "vip": False}, "technique": "partitions", "intention": "Panier moyen standard"},
        {"entrees": {"total": 30, "nb_articles": 2, "vip": False}, "technique": "partitions", "intention": "Petit panier : livraison payante"},
        {"entrees": {"total": 150, "nb_articles": 3, "vip": False}, "technique": "partitions", "intention": "Gros panier : remise 10 %"},
        {"entrees": {"total": 60, "nb_articles": 12, "vip": False}, "technique": "partitions", "intention": "Panier en lot"},
        {"entrees": {"total": 80, "nb_articles": 2, "vip": False}, "technique": "decision", "intention": "Aucune condition vraie"},
        {"entrees": {"total": 80, "nb_articles": 2, "vip": True}, "technique": "decision", "intention": "VIP seul"},
        {"entrees": {"total": 80, "nb_articles": 12, "vip": False}, "technique": "decision", "intention": "Lot seul"},
        {"entrees": {"total": 80, "nb_articles": 12, "vip": True}, "technique": "decision", "intention": "VIP + lot"},
        {"entrees": {"total": 150, "nb_articles": 2, "vip": False}, "technique": "decision", "intention": "Seuil 100 € seul"},
        {"entrees": {"total": 150, "nb_articles": 2, "vip": True}, "technique": "decision", "intention": "Seuil 100 € + VIP"},
        {"entrees": {"total": 150, "nb_articles": 12, "vip": False}, "technique": "decision", "intention": "Seuil 100 € + lot"},
        {"entrees": {"total": 150, "nb_articles": 12, "vip": True}, "technique": "decision", "intention": "Toutes les conditions"},
        {"entrees": {"total": -0.01, "nb_articles": 1, "vip": False}, "technique": "erreur", "intention": "Total juste négatif"},
        {"entrees": {"total": 20, "nb_articles": -3, "vip": False}, "technique": "erreur", "intention": "Nombre d'articles négatif"},
        {"entrees": {"total": 0, "nb_articles": 0, "vip": True}, "technique": "erreur", "intention": "Tout à zéro"},
        {"entrees": {"total": 0.01, "nb_articles": 10, "vip": False}, "technique": "erreur", "intention": "La remise lot rend-elle le prix négatif ?"},
        {"entrees": {"total": 3, "nb_articles": 50, "vip": True}, "technique": "erreur", "intention": "Remise lot plus grande que le panier"},
        {"entrees": {"total": 999999.99, "nb_articles": 1, "vip": True}, "technique": "erreur", "intention": "Montant énorme"},
        {"entrees": {"total": 52.63, "nb_articles": 3, "vip": True}, "technique": "erreur", "intention": "Seuil de livraison avant ou après remise ?"},
        {"entrees": {"total": 10.1, "nb_articles": 1, "vip": True}, "technique": "erreur", "intention": "Arrondi : 9,595 € doit donner 9,60 €"},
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

CHOIX = [
    "Calcul en centimes entiers pour garantir l'exactitude demandée par R6.",
    "Les 5 % VIP s'ajoutent au pourcentage de R2 et s'appliquent au total initial.",
    "La livraison s'applique aussi quand la remise lot ramène le montant à 0 €.",
]
