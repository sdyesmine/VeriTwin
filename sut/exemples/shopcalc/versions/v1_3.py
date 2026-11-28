"""ShopCalc - module de tarification."""
from decimal import Decimal, ROUND_HALF_UP

SEUIL_REMISE = Decimal("100")
SEUIL_LIVRAISON = Decimal("50")
FRAIS_LIVRAISON = Decimal("4.90")
REMISE_LOT = Decimal("5")


def calculer_prix(total, nb_articles, vip):
    if total < 0 or nb_articles < 1:
        raise ValueError("entree invalide")

    montant = Decimal(str(total))

    taux = Decimal("0")
    if montant >= SEUIL_REMISE:
        taux += Decimal("10")
    if vip and taux > 0:
        taux += Decimal("5")
    montant = montant * (1 - taux / 100)

    if nb_articles >= 10:
        montant = max(Decimal("0"), montant - REMISE_LOT)

    if montant < SEUIL_LIVRAISON:
        montant += FRAIS_LIVRAISON

    return float(montant.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
