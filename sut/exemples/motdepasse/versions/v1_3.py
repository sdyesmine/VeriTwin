"""Évaluation d'un mot de passe."""


def evaluer_mot_de_passe(mot_de_passe):
    if not isinstance(mot_de_passe, str):
        raise ValueError("le mot de passe doit etre une chaine")

    longueur = len(mot_de_passe)
    valide = (
        8 <= longueur <= 64
        and any(c.isupper() for c in mot_de_passe)
        and any(c.islower() for c in mot_de_passe)
        and any(c.isdigit() for c in mot_de_passe)
        and mot_de_passe.strip() == mot_de_passe
    )

    if not valide:
        force = "faible"
    elif longueur >= 12 and any(not c.isalnum() for c in mot_de_passe):
        force = "fort"
    else:
        force = "moyen"

    return {"valide": valide, "force": force}
