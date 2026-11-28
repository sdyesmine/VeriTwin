"""Réponses préenregistrées du mode démo pour l'évaluation des mots de passe."""

TESTEUR = {
    "regles": [
        {"id": "R1", "resume": "Entrée non textuelle : ValueError."},
        {"id": "R2", "resume": "8 à 64 caractères, une majuscule, une minuscule, un chiffre."},
        {"id": "R3", "resume": "Aucun espace, à aucune position."},
        {"id": "R4", "resume": "Force : faible, moyen, ou fort (12 caractères et un caractère spécial)."},
    ],
    "valeurs_test": {
        "mot_de_passe": ["Abcdef1", "Abcdefg1", "Abcdefgh1", "Abcdefghij1", "Abcdefghij1!", "Abcdefghijk1!",
                         "A" * 63 + "b1", "A" * 64 + "b1"],
    },
    "table_decision": {
        "conditions": ["longueur 8 à 64", "majuscule + minuscule + chiffre", "sans espace", ">= 12 et caractère spécial"],
        "colonnes": [
            {"valeurs": [False, None, None, None], "action": "faible"},
            {"valeurs": [True, False, None, None], "action": "faible"},
            {"valeurs": [True, True, False, None], "action": "faible"},
            {"valeurs": [True, True, True, False], "action": "moyen"},
            {"valeurs": [True, True, True, True], "action": "fort"},
        ],
    },
    "cas": [
        {"entrees": {"mot_de_passe": "Bonjour2026"}, "technique": "partitions", "intention": "Valide, moyen"},
        {"entrees": {"mot_de_passe": "abc"}, "technique": "partitions", "intention": "Trop court"},
        {"entrees": {"mot_de_passe": "Super!Secret#2026"}, "technique": "partitions", "intention": "Valide, fort"},
        {"entrees": {"mot_de_passe": 12345678}, "technique": "partitions", "intention": "Type invalide : nombre"},
        {"entrees": {"mot_de_passe": "bonjour2026"}, "technique": "decision", "intention": "Sans majuscule"},
        {"entrees": {"mot_de_passe": "BONJOUR2026"}, "technique": "decision", "intention": "Sans minuscule"},
        {"entrees": {"mot_de_passe": "Bonjourtoutlemonde"}, "technique": "decision", "intention": "Sans chiffre"},
        {"entrees": {"mot_de_passe": "Bonjour 2026"}, "technique": "decision", "intention": "Avec un espace"},
        {"entrees": {"mot_de_passe": "Securite!202"}, "technique": "erreur", "intention": "Exactement 12 caractères avec spécial"},
        {"entrees": {"mot_de_passe": "Mon Passe123"}, "technique": "erreur", "intention": "Espace au milieu"},
        {"entrees": {"mot_de_passe": " MonPasse123"}, "technique": "erreur", "intention": "Espace au début"},
        {"entrees": {"mot_de_passe": ""}, "technique": "erreur", "intention": "Chaîne vide"},
        {"entrees": {"mot_de_passe": None}, "technique": "erreur", "intention": "Valeur absente"},
        {"entrees": {"mot_de_passe": "Éléphant2026"}, "technique": "erreur", "intention": "Lettres accentuées"},
    ],
    "ambiguites": [
        "R2 : les lettres accentuées (É, ç) comptent-elles comme majuscules ou minuscules ?",
        "R3 : les autres caractères d'espacement (tabulation, saut de ligne) sont-ils aussi interdits ?",
        "R4 : un espace compte-t-il comme caractère spécial pour un mot de passe déjà invalide ?",
    ],
}

JUMEAU = '''def evaluer_mot_de_passe(mot_de_passe):
    """Implémentation indépendante écrite à partir de la spécification seule."""
    # R1 : le mot de passe doit être un texte
    if type(mot_de_passe) is not str:
        raise ValueError("Le mot de passe doit être une chaîne (R1)")

    n = len(mot_de_passe)
    a_majuscule = any(c.isupper() for c in mot_de_passe)
    a_minuscule = any(c.islower() for c in mot_de_passe)
    a_chiffre = any(c.isdigit() for c in mot_de_passe)
    a_espace = " " in mot_de_passe
    a_special = any(not c.isalnum() for c in mot_de_passe)

    # R2 + R3 : composition et absence d'espace
    valide = 8 <= n <= 64 and a_majuscule and a_minuscule and a_chiffre and not a_espace

    # R4 : force
    if not valide:
        return {"valide": False, "force": "faible"}
    if n >= 12 and a_special:
        return {"valide": True, "force": "fort"}
    return {"valide": True, "force": "moyen"}
'''

CHOIX = [
    "Les lettres accentuées sont traitées comme des lettres (isupper / islower de Python).",
    "Seul le caractère espace est interdit par R3.",
]
