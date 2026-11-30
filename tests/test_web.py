"""Tests du mode site web : navigateur piloté, détections automatiques et script généré.

Le navigateur est testé sur une page « piège » locale, construite pour contenir des
défauts connus : aucun accès à internet ni à l'IA n'est nécessaire.
"""
import ast
from types import SimpleNamespace

import pytest

from conftest import chrome_disponible
from veritwin.web import script
from veritwin.web.navigateur import Navigateur, resumer

PAGE_PIEGE = """<!doctype html><html><head><meta charset="utf-8"><title>Boutique piège</title></head><body>
<h1>Commande</h1>
<input id="prenom" placeholder="Prénom">
<input id="nom" placeholder="Nom" oninput="this.value=''">
<select id="tri"><option>Nom</option><option>Prix</option></select>
<button id="valider" onclick="document.getElementById('msg').textContent='Merci'">Valider</button>
<button id="alerte" onclick="alert('Veuillez remplir le nom')">Payer</button>
<p id="msg"></p>
<img src="introuvable.png" alt="produit">
<script>window.setTimeout(() => { throw new Error('plantage volontaire'); }, 50);</script>
</body></html>"""

navigateur_requis = pytest.mark.skipif(not chrome_disponible(), reason="Chrome n'est pas installé")


@pytest.fixture
def nav(tmp_path):
    page = tmp_path / "piege.html"
    page.write_text(PAGE_PIEGE, encoding="utf-8")
    n = Navigateur(page.as_uri()).demarrer()
    n.nouvelle_session()
    yield n
    n.fermer()


def id_de(obs, label):
    return next(e["id"] for e in obs["elements"] if e["label"] == label)


@navigateur_requis
class TestNavigateur:
    def test_observation_des_elements(self, nav):
        obs = nav.observer()
        labels = [e["label"] for e in obs["elements"]]
        assert {"Prénom", "Nom", "Valider"} <= set(labels)
        assert next(e for e in obs["elements"] if e["label"] == "Valider")["selecteur"] == "#valider"
        assert "Commande" in obs["texte"]

    def test_saisie_correcte_sans_anomalie(self, nav):
        obs = nav.observer()
        _, trace, erreur = nav.executer({"type": "fill", "element": id_de(obs, "Prénom"), "texte": "Yesmine"})
        assert erreur is None and trace == {"type": "fill", "selecteur": "#prenom", "valeur": "Yesmine", "nom": "Prénom"}
        assert not [a for a in nav.anomalies if a["genre"] == "saisie"]

    def test_champ_qui_efface_la_saisie_detecte(self, nav):
        obs = nav.observer()
        nav.executer({"type": "fill", "element": id_de(obs, "Nom"), "texte": "Saied"})
        assert any(a["genre"] == "saisie" and "Nom" in a["message"] for a in nav.anomalies)

    def test_image_cassee_et_erreur_js_detectees(self, nav):
        nav.page.wait_for_timeout(300)
        nav.observer()
        genres = {a["genre"] for a in nav.anomalies}
        assert {"image", "erreur_js"} <= genres

    def test_clic_et_element_inexistant(self, nav):
        obs = nav.observer()
        description, _, erreur = nav.executer({"type": "click", "element": id_de(obs, "Valider")})
        assert erreur is None and "Valider" in description
        assert nav.page.inner_text("#msg") == "Merci"
        assert nav.executer({"type": "click", "element": 999})[2] is not None

    def test_fenetre_d_alerte_lue_et_fermee(self, nav):
        obs = nav.observer()
        _, _, erreur = nav.executer({"type": "click", "element": id_de(obs, "Payer")})
        assert erreur is None
        assert nav.alertes == ["Veuillez remplir le nom"]
        assert "« Veuillez remplir le nom »" in resumer(nav.observer(), nav.alertes)

    def test_capture_pour_l_ia_reduite(self, nav):
        import base64
        import io

        from PIL import Image
        img = Image.open(io.BytesIO(base64.b64decode(nav.capture_ia())))
        assert max(img.size) <= 900


@pytest.mark.parametrize("statut, signale", [(401, False), (403, False), (404, True), (500, True)])
def test_erreurs_http_signalees_sauf_acces_protege(nav, statut, signale):
    nav.hote, nav.anomalies = "exemple.fr", []
    nav._reponse(SimpleNamespace(status=statut, url="https://exemple.fr/page"))
    assert bool(nav.anomalies) == signale


def test_resume_de_page():
    obs = {"url": "https://x", "titre": "T", "texte": "Bonjour",
           "elements": [{"id": 1, "tag": "input", "type": "", "label": "Nom", "selecteur": "#nom", "valeur": ""},
                        {"id": 2, "tag": "button", "type": "", "label": "OK", "selecteur": "#ok"}],
           "images": {"total": 6, "distinctes": 1, "cassees": []}}
    texte = resumer(obs)
    assert "[1] champ texte « Nom »" in texte and "[2] bouton « OK »" in texte
    assert "6 (1 fichier(s) d'image distinct(s))" in texte


def test_script_genere_est_du_python_valide():
    scenarios = [{"titre": "Achat complet", "attendu": "La commande est validée",
                  "actions": [{"type": "fill", "selecteur": "#nom", "valeur": 'O"Neil'},
                              {"type": "click", "selecteur": "#ok"},
                              {"type": "click", "selecteur": None, "nom": "image"}],
                  "bugs": [{"titre": "Nom effacé", "attendu": "Nom affiché", "obtenu": "vide"}]},
                 {"titre": "Scénario vide", "attendu": "", "actions": [], "bugs": []}]
    code = script.generer("https://exemple.fr", scenarios)
    ast.parse(code)
    assert "def test_01_achat_complet(page):" in code
    assert 'to_have_value("O\\"Neil")' in code
    assert "# Bug constaté par VeriTwin : Nom effacé" in code
