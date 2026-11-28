"""Calcul de la moyenne et de la mention."""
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
    elif moyenne <= 14:
        mention = "Assez bien"
    elif moyenne < 16:
        mention = "Bien"
    else:
        mention = "Très bien"

    return {"moyenne": float(moyenne), "mention": mention}
