"""Catalogue des programmes que VeriTwin sait tester.

- Les EXEMPLES fournis (ShopCalc, notes, mot de passe) : chacun a une version
  correcte (référence, jamais montrée à l'IA) et des versions avec des bugs
  injectés volontairement, pour mesurer objectivement ce que VeriTwin trouve.
- Le code PERSONNEL collé par l'utilisateur : n'importe quelle fonction Python.
"""
import importlib

from veritwin.sujet import Sujet, analyser_signature

IDS = ["shopcalc", "notes", "motdepasse"]
EXEMPLES = {i: importlib.import_module(f"sut.exemples.{i}") for i in IDS}


def exemple(ex_id):
    if ex_id not in EXEMPLES:
        raise KeyError(f"Exemple inconnu : {ex_id}")
    return EXEMPLES[ex_id]


def version(ex_id, vid):
    for v in exemple(ex_id).VERSIONS:
        if v["id"] == vid:
            return v
    raise KeyError(f"Version inconnue : {vid}")


def source_bugs(ex_id, ids):
    ex = exemple(ex_id)
    s = ex.REFERENCE
    for b in ids:
        for old, new in ex.BUGS[b]["patch"]:
            assert s.count(old) == 1, (ex_id, b, old)
            s = s.replace(old, new)
    return s


def source_version(ex_id, vid):
    return source_bugs(ex_id, version(ex_id, vid)["bugs"])


def sujet_exemple(ex_id, vid):
    ex, v = exemple(ex_id), version(ex_id, vid)
    source = source_version(ex_id, vid)
    fonction, params = analyser_signature(source, ex.FONCTION)
    return Sujet(id=ex.ID, nom=ex.NOM, domaine=ex.DOMAINE, spec=ex.SPEC, source=source, fonction=fonction,
                 params=params, version=v, reference=ex.REFERENCE,
                 bugs=ex.BUGS, demo=importlib.import_module(f"sut.exemples.{ex_id}.demo"))


def sujet_perso(spec, code, nom_fonction=None):
    if len(spec.strip()) < 20:
        raise ValueError("Le cahier des charges est trop court pour être testé.")
    fonction, params = analyser_signature(code, nom_fonction or None)
    return Sujet(id="perso", nom="Code fourni", domaine="Fonction fournie par l'utilisateur", spec=spec,
                 source=code if code.endswith("\n") else code + "\n", fonction=fonction, params=params,
                 version={"id": "perso", "nom": "Code fourni", "desc": "Code collé dans VeriTwin", "bugs": []})


def sujet_projet(cle, fichier, fonction, spec):
    """Une fonction choisie dans un projet importé (GitHub, .zip, dossier) ; exécutée dans le contexte du projet."""
    from veritwin import projet as P
    if len(spec.strip()) < 20:
        raise ValueError("Le cahier des charges est trop court pour être testé.")
    from veritwin import langages as L
    p = P.projet(cle)
    source = P.lire_fichier(p, fichier)
    langage = L.detecter(fichier)
    if langage != "python":
        lang = L.LANGAGES[langage]
        if not lang.executable:
            raise ValueError(lang.raison())
        try:
            f = L.trouver(source, langage, fonction)
        except L.ErreurLangage as e:
            raise ValueError(str(e)) from None
        return Sujet(id="projet", nom=f"{p.nom} · {f.nom}", domaine=f"{fichier} ({lang.nom}, {p.origine})", spec=spec,
                     source=source if source.endswith("\n") else source + "\n", fonction=f.nom, params=f.params,
                     version={"id": "projet", "nom": fichier, "desc": f"{p.origine} : {p.detail}", "bugs": []},
                     contexte={"racine": str(p.racine), "fichier": fichier, "classe": f.classe},
                     langage=langage, types=f.types)
    fonction, params = analyser_signature(source, fonction)
    chemin_import, paquet = P.emplacement_import(p.racine, fichier)
    return Sujet(id="projet", nom=f"{p.nom} · {fonction}", domaine=f"{fichier} ({p.origine})", spec=spec,
                 source=source if source.endswith("\n") else source + "\n", fonction=fonction, params=params,
                 version={"id": "projet", "nom": fichier, "desc": f"{p.origine} : {p.detail}", "bugs": []},
                 contexte={"racine": str(p.racine), "chemin_import": str(chemin_import), "paquet": paquet})


def lister():
    """Résumé des exemples pour l'interface."""
    out = []
    for i in IDS:
        ex = EXEMPLES[i]
        _, params = analyser_signature(ex.REFERENCE, ex.FONCTION)
        out.append({"id": i, "nom": ex.NOM, "domaine": ex.DOMAINE, "fonction": ex.FONCTION, "params": params,
                    "signature": f"{ex.FONCTION}({', '.join(params)})", "spec": ex.SPEC,
                    "versions": ex.VERSIONS})
    return out


def ecrire_versions():
    """Écrit chaque version dans le dossier versions/ de son exemple, pour pouvoir les consulter."""
    for i, ex in EXEMPLES.items():
        d = ex.ICI / "versions"
        d.mkdir(exist_ok=True)
        for v in ex.VERSIONS:
            nom = v["id"].replace(".", "_").replace("-", "_") + ".py"
            (d / nom).write_text(source_version(i, v["id"]), encoding="utf-8")
