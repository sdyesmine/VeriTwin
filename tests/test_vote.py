"""Tests du vote des arbitres, à partir de situations réellement observées avec Gemini."""
from veritwin.pipeline import normaliser_verdict, voter


def defaut(regle, coupable, cas=(1,), titre="D"):
    return {"titre": titre, "regle": regle, "coupable": coupable, "gravite": "majeure", "explication": "",
            "cas": list(cas), "attendu_exemple": "", "obtenu_exemple": ""}


def verdict(*defauts):
    return {"defauts": list(defauts), "synthese": ""}


def cles(defauts):
    return sorted((d["regle"], d["coupable"]) for d in defauts)


def test_erreur_isolee_ecartee():
    """Un arbitre accuse le jumeau pour R6, les deux autres le programme : le programme est retenu."""
    v = [verdict(defaut("R2", "programme"), defaut("R6", "programme")),
         verdict(defaut("R2", "programme"), defaut("R6", "programme")),
         verdict(defaut("R2", "programme"), defaut("R6", "jumeau"))]
    assert cles(voter(v)) == [("R2", "programme"), ("R6", "programme")]


def test_avis_minoritaire_supprime():
    v = [verdict(defaut("R2", "programme"), defaut("R3", "jumeau")),
         verdict(defaut("R2", "programme")),
         verdict(defaut("R2", "programme"))]
    assert cles(voter(v)) == [("R2", "programme")]


def test_doublons_regroupes_et_cas_reunis():
    """« 0 article » et « articles négatifs » (même règle R1) deviennent un seul défaut."""
    v = [verdict(defaut("R1", "programme", (1,), "0 article"), defaut("R1", "programme", (2, 3), "négatif")),
         verdict(defaut("R1", "programme", (4,))),
         verdict(defaut("R1", "programme", (1,)))]
    resultat = voter(v)
    assert len(resultat) == 1
    assert resultat[0]["cas"] == [1, 2, 3, 4]
    assert resultat[0]["votes"] == "3/3"


def test_contradiction_programme_jumeau_resolue():
    v = [verdict(defaut("R2", "programme"), defaut("R2", "jumeau")),
         verdict(defaut("R2", "programme"), defaut("R2", "jumeau")),
         verdict(defaut("R2", "programme"))]
    assert cles(voter(v)) == [("R2", "programme")]


def test_programme_et_ambiguite_peuvent_coexister():
    v = [verdict(defaut("R1", "programme"), defaut("R1", "specification"))] * 3
    assert cles(voter(v)) == [("R1", "programme"), ("R1", "specification")]


def test_un_seul_arbitre_mode_demo():
    assert cles(voter([verdict(defaut("R2", "programme"))])) == [("R2", "programme")]


def test_normalisation_des_reponses_mal_formees():
    """Réponse observée : une liste au lieu d'un objet, des règles « R2, R3 », des numéros « #12 »."""
    brut = [{"defauts": [{"regle": "R2, R3", "coupable": "inconnu", "cas": ["#12", "x", 99], "gravite": "grave"}]}]
    d = normaliser_verdict(brut, ids_valides={12})["defauts"][0]
    assert d["regle"] == "R2" and d["coupable"] == "programme" and d["cas"] == [12] and d["gravite"] == "majeure"
