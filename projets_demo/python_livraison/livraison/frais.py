from .tarifs import GROS, MAJORATION_EXPRESS, MOYEN, PETIT


def frais_livraison(poids, express):
    """Frais de livraison d'un colis, en euros.

    R1. Si poids est inférieur ou égal à 0, lever ValueError.
    R2. Moins de 2 kg : 5 euros.
    R3. De 2 kg (inclus) à 10 kg (exclu) : 8 euros.
    R4. 10 kg ou plus : 12 euros.
    R5. Si express est vrai, les frais sont majorés de 50 %.
    """
    if poids <= 0:
        raise ValueError("poids invalide")
    if poids <= 2:
        frais = PETIT
    elif poids < 10:
        frais = MOYEN
    else:
        frais = GROS
    return frais * MAJORATION_EXPRESS if express else frais
