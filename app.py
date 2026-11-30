"""VeriTwin — serveur web. Lancer avec :  python app.py   puis ouvrir http://localhost:5000"""
import json
import math
import os
import secrets

from flask import Flask, Response, jsonify, request, send_from_directory, stream_with_context

from sut import catalogue
from veritwin.llm import ErreurIA, IA
from veritwin.pipeline import flux_analyse, flux_banc
from veritwin import projet as projets
from veritwin.projet import ErreurProjet
from veritwin.sujet import ErreurSujet
from veritwin.web.agent import RESULTATS as RESULTATS_WEB
from veritwin.web.agent import flux_web

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = projets.TAILLE_ARCHIVE_MAX + 1024 * 1024   # archive .zip envoyée
catalogue.ecrire_versions()

# Code fourni par l'utilisateur, en attente d'analyse (clé -> spécification et code)
CODES_PERSO = {}


def json_navigateur(v):
    """Le navigateur refuse NaN et l'infini en JSON : on les transforme en texte."""
    if isinstance(v, float) and not math.isfinite(v):
        return repr(v)
    if isinstance(v, dict):
        return {k: json_navigateur(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [json_navigateur(x) for x in v]
    return v


def sse(generateur):
    def flux():
        for e in generateur:
            yield f"data: {json.dumps(json_navigateur(e), ensure_ascii=False)}\n\n"
    return Response(stream_with_context(flux()), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


def etat_ia():
    try:
        ia = IA()
        return {"mode": ia.fournisseur, "modele": ia.modele, "roles": ia.roles(), "erreur": None}
    except ErreurIA as e:
        return {"mode": "erreur", "modele": "", "roles": {}, "erreur": str(e)}


INTERFACE_REACT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "app", "index.html")


@app.get("/")
def accueil():
    """Interface React (dossier frontend/, compilée dans static/app/) ; sinon l'ancienne page HTML."""
    if os.path.exists(INTERFACE_REACT):
        return send_from_directory(os.path.join("static", "app"), "index.html")
    return send_from_directory("static", "index.html")


@app.get("/api/config")
def api_config():
    return jsonify({**etat_ia(), "exemples": catalogue.lister()})


@app.post("/api/perso")
def api_perso():
    """Vérifie le code fourni (syntaxe, fonction, paramètres) et le met en attente d'analyse."""
    d = request.get_json(force=True, silent=True) or {}
    spec, code, nom = d.get("spec", ""), d.get("code", ""), (d.get("fonction") or "").strip()
    if len(spec) > 20000 or len(code) > 50000:
        return jsonify({"erreur": "Le texte fourni est trop long."}), 400
    try:
        sujet = catalogue.sujet_perso(spec, code, nom or None)
    except (ErreurSujet, ValueError) as e:
        return jsonify({"erreur": str(e)}), 400
    cle = secrets.token_urlsafe(8)
    CODES_PERSO[cle] = {"spec": spec, "code": code, "fonction": sujet.fonction}
    return jsonify({"cle": cle, "fonction": sujet.fonction, "params": sujet.params, "signature": sujet.signature})


@app.get("/api/analyse")
def api_analyse():
    cle = request.args.get("perso")
    if cle:
        d = CODES_PERSO.get(cle)
        if not d:
            return jsonify({"erreur": "Code introuvable : soumettez-le à nouveau."}), 404
        if "projet" in d:
            return sse(flux_analyse(lambda: catalogue.sujet_projet(d["projet"], d["fichier"], d["fonction"], d["spec"])))
        return sse(flux_analyse(lambda: catalogue.sujet_perso(d["spec"], d["code"], d["fonction"])))
    ex_id = request.args.get("exemple", "shopcalc")
    vid = request.args.get("version", "v2.0-rc")
    return sse(flux_analyse(lambda: catalogue.sujet_exemple(ex_id, vid)))


# ------------------------------------------------------------------ Mode « projet » (GitHub, .zip, dossier local)
def _importer(fabrique):
    try:
        return jsonify(projets.scanner(fabrique()))
    except ErreurProjet as e:
        return jsonify({"erreur": str(e)}), 400


@app.post("/api/projet/github")
def api_projet_github():
    d = request.get_json(force=True, silent=True) or {}
    return _importer(lambda: projets.importer_github(d.get("url") or ""))


@app.post("/api/projet/zip")
def api_projet_zip():
    f = request.files.get("archive")
    if not f or not f.filename:
        return jsonify({"erreur": "Aucune archive reçue."}), 400
    if not f.filename.lower().endswith(".zip"):
        return jsonify({"erreur": "Le fichier doit être une archive .zip."}), 400
    return _importer(lambda: projets.importer_zip(f.read(), f.filename))


@app.post("/api/projet/local")
def api_projet_local():
    d = request.get_json(force=True, silent=True) or {}
    return _importer(lambda: projets.importer_local(d.get("chemin") or ""))


@app.get("/api/projet/<cle>/fichier")
def api_projet_fichier(cle):
    try:
        return jsonify({"code": projets.lire_fichier(projets.projet(cle), request.args.get("chemin", ""))})
    except ErreurProjet as e:
        return jsonify({"erreur": str(e)}), 404


@app.post("/api/projet/<cle>/preparer")
def api_projet_preparer(cle):
    """Vérifie la fonction choisie et son cahier des charges, puis met l'analyse en attente (comme /api/perso)."""
    d = request.get_json(force=True, silent=True) or {}
    fichier, fonction, spec = d.get("fichier") or "", (d.get("fonction") or "").strip(), d.get("spec") or ""
    if len(spec) > 20000:
        return jsonify({"erreur": "Le cahier des charges est trop long."}), 400
    try:
        sujet = catalogue.sujet_projet(cle, fichier, fonction, spec)
    except (ErreurProjet, ErreurSujet, ValueError) as e:
        return jsonify({"erreur": str(e)}), 400
    cle_analyse = secrets.token_urlsafe(8)
    CODES_PERSO[cle_analyse] = {"projet": cle, "fichier": fichier, "fonction": sujet.fonction, "spec": spec}
    return jsonify({"cle": cle_analyse, "signature": sujet.signature})


@app.errorhandler(413)
def trop_gros(_):
    return jsonify({"erreur": "L'archive est trop volumineuse (plus de 60 Mo)."}), 413


# ------------------------------------------------------------------ Mode « site web »
CIBLES_WEB = {}


@app.post("/api/web/preparer")
def api_web_preparer():
    """Vérifie l'adresse du site et met le test en attente (les identifiants ne passent pas dans l'URL)."""
    d = request.get_json(force=True, silent=True) or {}
    url = (d.get("url") or "").strip()
    if not url.startswith(("http://", "https://")):
        return jsonify({"erreur": "L'adresse doit commencer par http:// ou https://"}), 400
    cle = secrets.token_urlsafe(8)
    CIBLES_WEB[cle] = {"url": url, "identifiant": (d.get("identifiant") or "").strip(),
                       "mot_de_passe": d.get("mot_de_passe") or "", "consignes": (d.get("consignes") or "").strip()[:800],
                       "visible": bool(d.get("visible"))}
    return jsonify({"cle": cle})


@app.get("/api/web")
def api_web():
    cible = CIBLES_WEB.pop(request.args.get("cle", ""), None)
    if not cible:
        return jsonify({"erreur": "Test introuvable : relancez-le."}), 404
    return sse(flux_web(cible))


@app.get("/api/web/script/<rid>")
def api_web_script(rid):
    r = RESULTATS_WEB.get(rid)
    if not r:
        return jsonify({"erreur": "Script introuvable."}), 404
    return Response(r["script"], mimetype="text/x-python",
                    headers={"Content-Disposition": "attachment; filename=test_site_veritwin.py"})


@app.get("/api/banc")
def api_banc():
    return sse(flux_banc(request.args.get("exemple", "shopcalc")))


if __name__ == "__main__":
    port = int(os.environ.get("VERITWIN_PORT", "5000"))
    e = etat_ia()
    print(f"\n  VeriTwin  ->  http://localhost:{port}")
    if e["erreur"]:
        print(f"  Problème de configuration IA : {e['erreur']}")
    for role, desc in e["roles"].items():
        print(f"    {role:8} : {desc}")
    print()
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
