"""Exemple 2 : calcul de la moyenne et de la mention d'un étudiant."""
from pathlib import Path

ICI = Path(__file__).resolve().parent

ID = "notes"
NOM = "Moyenne et mention"
DOMAINE = "Calcul de la moyenne et de la mention d'un étudiant"
FONCTION = "calculer_mention"
SPEC = (ICI / "spec.md").read_text(encoding="utf-8")
TESTS_MANUELS = ICI / "tests_manuels.py"

REFERENCE = '''"""Calcul de la moyenne et de la mention."""
from decimal import Decimal, ROUND_HALF_UP


def calculer_mention(note_cc, note_examen):
    for note in (note_cc, note_examen):
        if note < 0 or note > 20:
            raise ValueError("note hors de l'intervalle [0, 20]")

    moyenne = Decimal(str(note_cc)) * Decimal("0.4") + Decimal(str(note_examen)) * Decimal("0.6")
    moyenne = moyenne.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    if note_examen < 6:
        mention = "Ajourné"
    elif moyenne < 10:
        mention = "Ajourné"
    elif moyenne < 12:
        mention = "Passable"
    elif moyenne < 14:
        mention = "Assez bien"
    elif moyenne < 16:
        mention = "Bien"
    else:
        mention = "Très bien"

    return {"moyenne": float(moyenne), "mention": mention}
'''

BUGS = {
    "M1": {
        "titre": "Un 14 de moyenne reçoit « Assez bien » au lieu de « Bien »", "regle": "R4", "gravite": "majeure",
        "patch": [("    elif moyenne < 14:", "    elif moyenne <= 14:")],
        "explication": "R4 donne « Bien » à partir de 14 inclus. Le programme garde « Assez bien » jusqu'à 14 compris.",
        "erreur": "Le développeur a inclus la borne 14 dans la mention « Assez bien ».",
        "defaut": "Opérateur <= au lieu de < sur le seuil de 14.",
        "defaillance": "Un étudiant avec exactement 14 de moyenne obtient une mention inférieure.",
        "correction": "Remplacer <= par < : `elif moyenne < 14:`.",
    },
    "M2": {
        "titre": "Note éliminatoire appliquée à 6", "regle": "R3", "gravite": "majeure",
        "patch": [("    if note_examen < 6:", "    if note_examen <= 6:")],
        "explication": "R3 n'élimine que les notes d'examen strictement inférieures à 6. Le programme ajourne aussi un 6.",
        "erreur": "Confusion entre « inférieure à 6 » et « inférieure ou égale à 6 ».",
        "defaut": "Opérateur <= au lieu de < sur la note éliminatoire.",
        "defaillance": "Un étudiant avec 6 à l'examen est ajourné à tort, même avec une bonne moyenne.",
        "correction": "Remplacer <= par < : `if note_examen < 6:`.",
    },
    "M3": {
        "titre": "Coefficients du contrôle continu et de l'examen inversés", "regle": "R2", "gravite": "critique",
        "patch": [('Decimal(str(note_cc)) * Decimal("0.4") + Decimal(str(note_examen)) * Decimal("0.6")',
                   'Decimal(str(note_cc)) * Decimal("0.6") + Decimal(str(note_examen)) * Decimal("0.4")')],
        "explication": "R2 pondère le contrôle continu à 40 % et l'examen à 60 %. Le programme fait l'inverse.",
        "erreur": "Les coefficients ont été intervertis lors de la saisie.",
        "defaut": "Le contrôle continu est multiplié par 0,6 et l'examen par 0,4.",
        "defaillance": "Toutes les moyennes sont fausses dès que les deux notes diffèrent.",
        "correction": "Appliquer 0,4 au contrôle continu et 0,6 à l'examen.",
    },
    "M4": {
        "titre": "Note supérieure à 20 acceptée", "regle": "R1", "gravite": "majeure",
        "patch": [("        if note < 0 or note > 20:", "        if note < 0:")],
        "explication": "R1 impose des notes entre 0 et 20. Le programme accepte une note de 25.",
        "erreur": "La borne supérieure de la validation a été oubliée.",
        "defaut": "Absence du contrôle `note > 20`.",
        "defaillance": "Une erreur de saisie (25/20) produit une moyenne et une mention au lieu d'une erreur.",
        "correction": "Rétablir la condition `or note > 20`.",
    },
}

VERSIONS = [
    {"id": "v1.0", "nom": "v1.0 — Stable", "desc": "Version utilisée au dernier semestre", "bugs": []},
    {"id": "v1.1", "nom": "v1.1 — Nouvelles mentions", "desc": "Révision des seuils de mention", "bugs": ["M1"]},
    {"id": "v1.2", "nom": "v1.2 — Règle éliminatoire", "desc": "Ajout de la note éliminatoire", "bugs": ["M2"]},
    {"id": "v1.3", "nom": "v1.3 — Nouveaux coefficients", "desc": "Changement de la pondération", "bugs": ["M3"]},
    {"id": "v1.4", "nom": "v1.4 — Simplification", "desc": "Nettoyage des contrôles de saisie", "bugs": ["M4"]},
    {"id": "v2.0-rc", "nom": "v2.0-rc — Release candidate", "desc": "Version prévue pour le prochain semestre",
     "bugs": ["M1", "M4"]},
]
