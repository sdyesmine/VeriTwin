"""Réponses préenregistrées du mode démo pour le calcul de la mention."""

TESTEUR = {
    "regles": [
        {"id": "R1", "resume": "Notes entre 0 et 20 inclus, sinon ValueError."},
        {"id": "R2", "resume": "Moyenne = 0,4 × CC + 0,6 × examen, arrondie au centième."},
        {"id": "R3", "resume": "Examen < 6 : Ajourné quelle que soit la moyenne."},
        {"id": "R4", "resume": "Mentions par tranches : 10, 12, 14, 16."},
    ],
    "valeurs_test": {
        "note_cc": [-0.01, 0, 10, 13.33, 20, 20.01],
        "note_examen": [5.99, 6, 10, 12, 14, 16, 20, 20.5],
    },
    "table_decision": {
        "conditions": ["notes dans [0, 20]", "examen >= 6", "moyenne >= 10"],
        "colonnes": [
            {"valeurs": [False, None, None], "action": "ValueError"},
            {"valeurs": [True, False, True], "action": "Ajourné (éliminatoire)"},
            {"valeurs": [True, True, False], "action": "Ajourné"},
            {"valeurs": [True, True, True], "action": "mention selon la moyenne"},
        ],
    },
    "cas": [
        {"entrees": {"note_cc": 12, "note_examen": 12}, "technique": "partitions", "intention": "Mention Assez bien"},
        {"entrees": {"note_cc": 9, "note_examen": 7}, "technique": "partitions", "intention": "Moyenne insuffisante"},
        {"entrees": {"note_cc": 25, "note_examen": 12}, "technique": "partitions", "intention": "Classe invalide : note > 20"},
        {"entrees": {"note_cc": 12, "note_examen": -3}, "technique": "partitions", "intention": "Classe invalide : note < 0"},
        {"entrees": {"note_cc": 18, "note_examen": 17}, "technique": "partitions", "intention": "Mention Très bien"},
        {"entrees": {"note_cc": 20, "note_examen": 5}, "technique": "decision", "intention": "Éliminatoire malgré une bonne moyenne"},
        {"entrees": {"note_cc": 4, "note_examen": 8}, "technique": "decision", "intention": "Examen validé mais moyenne < 10"},
        {"entrees": {"note_cc": 14, "note_examen": 14}, "technique": "decision", "intention": "Moyenne exactement 14"},
        {"entrees": {"note_cc": 20, "note_examen": 6}, "technique": "erreur", "intention": "Examen exactement 6 : non éliminatoire"},
        {"entrees": {"note_cc": 10, "note_examen": 20}, "technique": "erreur", "intention": "Notes différentes : vérifie les coefficients"},
        {"entrees": {"note_cc": 0, "note_examen": 0}, "technique": "erreur", "intention": "Notes minimales"},
        {"entrees": {"note_cc": 20, "note_examen": 20}, "technique": "erreur", "intention": "Notes maximales"},
        {"entrees": {"note_cc": 13.33, "note_examen": 13.33}, "technique": "erreur", "intention": "Arrondi au centième"},
    ],
    "ambiguites": [
        "R2 : faut-il arrondir la moyenne avant de déterminer la mention (lecture retenue : oui) ?",
        "R3 : la mention « Ajourné » pour note éliminatoire doit-elle se distinguer d'un ajournement à la moyenne ?",
        "R1 : une note avec plus de deux décimales est-elle acceptée telle quelle ?",
    ],
}

JUMEAU = '''from decimal import Decimal, ROUND_HALF_UP


def calculer_mention(note_cc, note_examen):
    """Implémentation indépendante écrite à partir de la spécification seule."""
    # R1 : chaque note dans [0, 20]
    if not (0 <= note_cc <= 20) or not (0 <= note_examen <= 20):
        raise ValueError("Note hors de [0, 20] (R1)")

    # R2 : moyenne pondérée, arrondie au centième (demi vers le haut)
    brute = Decimal(str(note_cc)) * Decimal("0.4") + Decimal(str(note_examen)) * Decimal("0.6")
    moyenne = brute.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # R3 : note éliminatoire
    if note_examen < 6:
        return {"moyenne": float(moyenne), "mention": "Ajourné"}

    # R4 : mention par tranches
    seuils = [(16, "Très bien"), (14, "Bien"), (12, "Assez bien"), (10, "Passable")]
    for seuil, nom in seuils:
        if moyenne >= seuil:
            return {"moyenne": float(moyenne), "mention": nom}
    return {"moyenne": float(moyenne), "mention": "Ajourné"}
'''

CHOIX = [
    "La moyenne est arrondie avant de déterminer la mention.",
    "La note éliminatoire produit la même mention « Ajourné » que la moyenne insuffisante.",
]
