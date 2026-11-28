"""Exemple 3 : évaluation de la validité et de la force d'un mot de passe."""
from pathlib import Path

ICI = Path(__file__).resolve().parent

ID = "motdepasse"
NOM = "Mot de passe"
DOMAINE = "Évaluation de la validité et de la force d'un mot de passe"
FONCTION = "evaluer_mot_de_passe"
SPEC = (ICI / "spec.md").read_text(encoding="utf-8")
TESTS_MANUELS = ICI / "tests_manuels.py"

REFERENCE = '''"""Évaluation d'un mot de passe."""


def evaluer_mot_de_passe(mot_de_passe):
    if not isinstance(mot_de_passe, str):
        raise ValueError("le mot de passe doit etre une chaine")

    longueur = len(mot_de_passe)
    valide = (
        8 <= longueur <= 64
        and any(c.isupper() for c in mot_de_passe)
        and any(c.islower() for c in mot_de_passe)
        and any(c.isdigit() for c in mot_de_passe)
        and " " not in mot_de_passe
    )

    if not valide:
        force = "faible"
    elif longueur >= 12 and any(not c.isalnum() for c in mot_de_passe):
        force = "fort"
    else:
        force = "moyen"

    return {"valide": valide, "force": force}
'''

BUGS = {
    "P1": {
        "titre": "Mot de passe de 8 caractères refusé", "regle": "R2", "gravite": "majeure",
        "patch": [("        8 <= longueur <= 64", "        8 < longueur <= 64")],
        "explication": "R2 accepte les mots de passe de 8 caractères inclus. Le programme exige au moins 9 caractères.",
        "erreur": "Le développeur a compris « plus de 8 caractères ».",
        "defaut": "Opérateur < au lieu de <= sur la longueur minimale.",
        "defaillance": "« Abcdefg1 » (8 caractères, conforme) est déclaré invalide.",
        "correction": "Remplacer `8 < longueur` par `8 <= longueur`.",
    },
    "P2": {
        "titre": "Chiffre obligatoire non vérifié", "regle": "R2", "gravite": "critique",
        "patch": [("        and any(c.isdigit() for c in mot_de_passe)\n", "")],
        "explication": "R2 exige au moins un chiffre. Le programme accepte « Bonjourtoutlemonde » sans aucun chiffre.",
        "erreur": "Une condition de la règle de composition a été oubliée.",
        "defaut": "Absence du contrôle de présence d'un chiffre.",
        "defaillance": "Des mots de passe sans chiffre, plus faciles à deviner, sont acceptés.",
        "correction": "Ajouter `and any(c.isdigit() for c in mot_de_passe)`.",
    },
    "P3": {
        "titre": "Espaces au milieu du mot de passe acceptés", "regle": "R3", "gravite": "majeure",
        "patch": [('        and " " not in mot_de_passe', "        and mot_de_passe.strip() == mot_de_passe")],
        "explication": "R3 interdit un espace à n'importe quelle position. Le programme ne refuse que les espaces "
                       "au début ou à la fin.",
        "erreur": "Le développeur a confondu « contenir un espace » et « commencer ou finir par un espace ».",
        "defaut": "`strip()` ne détecte pas les espaces internes.",
        "defaillance": "« Mon Passe123 » est accepté alors qu'il contient un espace.",
        "correction": 'Tester `" " not in mot_de_passe`.',
    },
    "P4": {
        "titre": "Mot de passe de 12 caractères jamais « fort »", "regle": "R4", "gravite": "mineure",
        "patch": [("    elif longueur >= 12 and", "    elif longueur > 12 and")],
        "explication": "R4 classe « fort » dès 12 caractères avec un caractère spécial. Le programme exige 13 caractères.",
        "erreur": "Le développeur a compris « plus de 12 caractères ».",
        "defaut": "Opérateur > au lieu de >= sur le seuil de 12 caractères.",
        "defaillance": "« Securite!202 » (12 caractères, spécial) est classé « moyen » au lieu de « fort ».",
        "correction": "Remplacer `>` par `>=`.",
    },
}

VERSIONS = [
    {"id": "v1.0", "nom": "v1.0 — Stable", "desc": "Version en production", "bugs": []},
    {"id": "v1.1", "nom": "v1.1 — Politique de longueur", "desc": "Révision de la longueur minimale", "bugs": ["P1"]},
    {"id": "v1.2", "nom": "v1.2 — Allègement des règles", "desc": "Simplification des contrôles de composition", "bugs": ["P2"]},
    {"id": "v1.3", "nom": "v1.3 — Gestion des espaces", "desc": "Nouvelle détection des espaces", "bugs": ["P3"]},
    {"id": "v1.4", "nom": "v1.4 — Indicateur de force", "desc": "Refonte de l'indicateur de force", "bugs": ["P4"]},
    {"id": "v2.0-rc", "nom": "v2.0-rc — Release candidate", "desc": "Nouvelle page d'inscription",
     "bugs": ["P2", "P3"]},
]
