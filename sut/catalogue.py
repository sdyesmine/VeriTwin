"""Catalogue du logiciel sous test (SUT) : ShopCalc.

- SOURCE_REFERENCE : la version correcte (v1.0), qui sert de « vérité terrain »
  uniquement pour ÉVALUER VeriTwin (l'IA ne la voit jamais).
- BUGS : défauts réalistes injectés volontairement dans les autres versions.
- VERSIONS : les « releases » que l'on peut soumettre à VeriTwin.
"""
from pathlib import Path

ICI = Path(__file__).resolve().parent
SPEC = (ICI / "spec.md").read_text(encoding="utf-8")

SOURCE_REFERENCE = '''"""ShopCalc - module de tarification."""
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
    if vip:
        taux += Decimal("5")
    montant = montant * (1 - taux / 100)

    if nb_articles >= 10:
        montant = max(Decimal("0"), montant - REMISE_LOT)

    if montant < SEUIL_LIVRAISON:
        montant += FRAIS_LIVRAISON

    return float(montant.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
'''

BUGS = {
    "B1": {
        "titre": "Seuil de remise exclu (100 € pile)",
        "regle": "R2", "gravite": "majeure",
        "patch": [("if montant >= SEUIL_REMISE:", "if montant > SEUIL_REMISE:")],
        "explication": "R2 exige une remise « à partir de 100 € » (>=). Le programme n'accorde la remise "
                       "que strictement au-dessus de 100 €, donc un panier de 100,00 € pile est payé plein tarif.",
        "erreur": "Le développeur a compris « plus de 100 € » au lieu de « à partir de 100 € ».",
        "defaut": "Opérateur de comparaison > au lieu de >= sur le seuil de remise.",
        "defaillance": "Un client avec un panier de 100,00 € paie 100,00 € au lieu de 90,00 €.",
        "correction": "Remplacer > par >= dans la condition de remise.",
    },
    "B2": {
        "titre": "Livraison calculée sur le total avant remise",
        "regle": "R5", "gravite": "majeure",
        "patch": [("if montant < SEUIL_LIVRAISON:", "if Decimal(str(total)) < SEUIL_LIVRAISON:")],
        "explication": "R5 précise que le seuil de 50 € s'évalue « après toutes les remises ». Le programme "
                       "compare le total initial : un panier de 52,63 € VIP (49,99 € après remise) n'est pas facturé de livraison.",
        "erreur": "Mauvaise lecture de R5 : le seuil a été appliqué au total initial.",
        "defaut": "La condition de livraison teste `total` au lieu de `montant`.",
        "defaillance": "Des commandes passées sous 50 € après remise sont livrées gratuitement (perte de chiffre d'affaires).",
        "correction": "Tester le montant remisé : `if montant < SEUIL_LIVRAISON:`.",
    },
    "B3": {
        "titre": "Avantage VIP perdu en dessous de 100 €",
        "regle": "R3", "gravite": "majeure",
        "patch": [('    if vip:\n        taux += Decimal("5")',
                   '    if vip and taux > 0:\n        taux += Decimal("5")')],
        "explication": "R3 accorde 5 % aux VIP y compris sous 100 €. Le programme n'ajoute les 5 % que si la "
                       "remise de volume s'applique déjà : un VIP avec 80 € paie 80 € au lieu de 76 €.",
        "erreur": "Le développeur a cru que l'avantage VIP était un bonus sur la remise de volume.",
        "defaut": "Condition supplémentaire `taux > 0` sur l'avantage VIP.",
        "defaillance": "Les clients VIP ne reçoivent aucune remise sur les paniers de moins de 100 €.",
        "correction": "Supprimer la condition `taux > 0` : `if vip:`.",
    },
    "B4": {
        "titre": "Arrondi tronqué au lieu d'arrondi au plus proche",
        "regle": "R6", "gravite": "mineure",
        "patch": [("from decimal import Decimal, ROUND_HALF_UP", "from decimal import Decimal, ROUND_DOWN"),
                  ("rounding=ROUND_HALF_UP", "rounding=ROUND_DOWN")],
        "explication": "R6 impose un arrondi au centime le plus proche (0,005 vers le haut). Le programme tronque : "
                       "54,8985 € donne 54,89 € au lieu de 54,90 €.",
        "erreur": "Confusion entre « arrondir » et « tronquer » lors d'une optimisation.",
        "defaut": "Mode d'arrondi ROUND_DOWN au lieu de ROUND_HALF_UP.",
        "defaillance": "Le prix affiché est inférieur d'un centime dans environ la moitié des cas.",
        "correction": "Utiliser ROUND_HALF_UP.",
    },
    "B5": {
        "titre": "Remise lot non appliquée pour exactement 10 articles",
        "regle": "R4", "gravite": "majeure",
        "patch": [("if nb_articles >= 10:", "if nb_articles > 10:")],
        "explication": "R4 s'applique « à partir de 10 articles ». Le programme exige 11 articles ou plus.",
        "erreur": "Le développeur a compris « plus de 10 articles ».",
        "defaut": "Opérateur > au lieu de >= sur le nombre d'articles.",
        "defaillance": "Un client avec 10 articles ne reçoit pas les 5 € de remise lot.",
        "correction": "Remplacer > par >= dans la condition de remise lot.",
    },
    "B6": {
        "titre": "Commande avec 0 article acceptée",
        "regle": "R1", "gravite": "critique",
        "patch": [("if total < 0 or nb_articles < 1:", "if total < 0:")],
        "explication": "R1 impose de rejeter nb_articles < 1. Le programme ne valide que le total : une commande "
                       "vide est facturée au lieu de lever ValueError.",
        "erreur": "Une partie de la règle de validation a été oubliée lors d'une simplification.",
        "defaut": "Absence du contrôle `nb_articles < 1`.",
        "defaillance": "Le système accepte et facture des commandes de 0 article (ou d'un nombre négatif).",
        "correction": "Rétablir la condition `or nb_articles < 1`.",
    },
    "B7": {
        "titre": "Montant négatif possible avec la remise lot",
        "regle": "R4", "gravite": "critique",
        "patch": [('montant = max(Decimal("0"), montant - REMISE_LOT)', "montant = montant - REMISE_LOT")],
        "explication": "R4 interdit un montant négatif. Pour un petit panier de 10 articles (par ex. 0,01 €), "
                       "le programme calcule -4,99 € avant livraison.",
        "erreur": "La contrainte « minimum 0 € » de R4 n'a pas été implémentée.",
        "defaut": "La soustraction de la remise lot n'est pas bornée à 0.",
        "defaillance": "Le client paie moins que les frais de livraison, voire reçoit de l'argent.",
        "correction": 'Borner le résultat : `max(Decimal("0"), montant - REMISE_LOT)`.',
    },
}

VERSIONS = [
    {"id": "v1.0", "nom": "v1.0 — Stable", "desc": "Version en production", "bugs": []},
    {"id": "v1.1", "nom": "v1.1 — Correctif promotions", "desc": "Ajustement des seuils promotionnels", "bugs": ["B1"]},
    {"id": "v1.2", "nom": "v1.2 — Refonte livraison", "desc": "Nouveau calcul des frais de port", "bugs": ["B2"]},
    {"id": "v1.3", "nom": "v1.3 — Programme fidélité", "desc": "Refonte de l'avantage VIP", "bugs": ["B3"]},
    {"id": "v1.4", "nom": "v1.4 — Optimisation calculs", "desc": "Simplification des arrondis", "bugs": ["B4"]},
    {"id": "v1.5", "nom": "v1.5 — Offre lots", "desc": "Nouvelle remise sur les lots", "bugs": ["B5"]},
    {"id": "v1.6", "nom": "v1.6 — Nettoyage validation", "desc": "Simplification des contrôles d'entrée", "bugs": ["B6"]},
    {"id": "v1.7", "nom": "v1.7 — Remises cumulées", "desc": "Cumul remise lot et VIP", "bugs": ["B7"]},
    {"id": "v2.0-rc", "nom": "v2.0-rc — Release candidate", "desc": "Fusion de plusieurs branches avant mise en production",
     "bugs": ["B1", "B4", "B6"]},
]


def version(vid):
    for v in VERSIONS:
        if v["id"] == vid:
            return v
    raise KeyError(f"Version inconnue : {vid}")


def source_bugs(ids):
    s = SOURCE_REFERENCE
    for b in ids:
        for old, new in BUGS[b]["patch"]:
            assert s.count(old) == 1, (b, old)
            s = s.replace(old, new)
    return s


def source_version(vid):
    return source_bugs(version(vid)["bugs"])


def ecrire_versions():
    """Écrit chaque version dans sut/versions/ pour pouvoir les consulter."""
    d = ICI / "versions"
    d.mkdir(exist_ok=True)
    for v in VERSIONS:
        (d / f"{v['id'].replace('.', '_').replace('-', '_')}.py").write_text(source_version(v["id"]), encoding="utf-8")
