"""VeriTwin — serveur web. Lancer avec :  python app.py   puis ouvrir http://localhost:5000"""
import json

from flask import Flask, Response, jsonify, request, send_from_directory, stream_with_context

from sut import catalogue
from veritwin import config
from veritwin.pipeline import flux_analyse, flux_banc

app = Flask(__name__, static_folder="static", static_url_path="/static")
catalogue.ecrire_versions()


def sse(generateur):
    def flux():
        for e in generateur:
            yield f"data: {json.dumps(e, ensure_ascii=False)}\n\n"
    return Response(stream_with_context(flux()), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/")
def accueil():
    return send_from_directory("static", "index.html")


@app.get("/api/config")
def api_config():
    return jsonify({
        "mode": config.fournisseur(), "modele": config.modele(),
        "versions": catalogue.VERSIONS, "spec": catalogue.SPEC,
        "tests_manuels": (config.ROOT / "sut" / "tests_manuels.py").read_text(encoding="utf-8"),
    })


@app.get("/api/source/<vid>")
def api_source(vid):
    return jsonify({"source": catalogue.source_version(vid)})


@app.get("/api/analyse")
def api_analyse():
    return sse(flux_analyse(request.args.get("version", "v1.1")))


@app.get("/api/banc")
def api_banc():
    return sse(flux_banc())


if __name__ == "__main__":
    print(f"\n  VeriTwin  ->  http://localhost:5000   (IA : {config.fournisseur()} / {config.modele()})\n")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
