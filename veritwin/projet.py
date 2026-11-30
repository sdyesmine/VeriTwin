"""Mode « projet » : importer un projet entier (dépôt GitHub, archive .zip ou dossier local), dans n'importe
quel langage, et y choisir la fonction à tester (langages exécutables : voir veritwin/langages.py).

Le projet est toujours COPIÉ dans cache/projets/<clé>/ : VeriTwin n'écrit jamais dans le dossier
d'origine, et le code est exécuté dans ce contexte (les imports entre fichiers du projet marchent).
"""
import ast
import io
import re
import secrets
import shutil
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from . import config, langages

DOSSIER = config.CACHE_DIR / "projets"
TAILLE_ARCHIVE_MAX = 60 * 1024 * 1024        # archive téléchargée ou envoyée
TAILLE_PROJET_MAX = 200 * 1024 * 1024        # projet décompressé ou copié
NB_FICHIERS_MAX = 20000
TAILLE_PY_MAX = 300 * 1024                   # un fichier .py plus gros n'est pas analysé
NB_FONCTIONS_MAX = 1500
GARDER = 10                                  # nombre de projets importés conservés sur le disque

IGNORES = {".git", ".hg", ".svn", "__pycache__", "node_modules", "venv", ".venv", "env", ".env", ".tox", ".nox",
           ".mypy_cache", ".pytest_cache", ".ruff_cache", ".idea", ".vscode", "site-packages", "build", "dist",
           ".eggs", "htmlcov", "bin", "obj", "target", "vendor", ".next", ".nuxt", "coverage", ".gradle", "Pods"}


class ErreurProjet(Exception):
    pass


@dataclass
class Projet:
    cle: str
    nom: str
    origine: str        # « GitHub », « Archive .zip », « Dossier local »
    detail: str         # adresse, nom de fichier ou chemin
    racine: Path


PROJETS = {}   # clé -> Projet (en mémoire, le temps de la session du serveur)


# ------------------------------------------------------------------ Import
def _nouveau_dossier():
    DOSSIER.mkdir(parents=True, exist_ok=True)
    anciens = sorted((d for d in DOSSIER.iterdir() if d.is_dir()), key=lambda d: d.stat().st_mtime)
    for d in anciens[:max(0, len(anciens) - GARDER + 1)]:
        shutil.rmtree(d, ignore_errors=True)
        PROJETS.pop(d.name, None)
    cle = secrets.token_urlsafe(8)
    d = DOSSIER / cle
    d.mkdir()
    return cle, d


def _ignorer(parties):
    return any(p in IGNORES or p.endswith(".egg-info") for p in parties)


def extraire_zip(octets, dest):
    """Décompresse en refusant les chemins dangereux (« ../ », absolus) et les archives géantes."""
    try:
        z = zipfile.ZipFile(io.BytesIO(octets))
    except zipfile.BadZipFile:
        raise ErreurProjet("Le fichier n'est pas une archive .zip valide.") from None
    membres = [m for m in z.infolist() if not m.is_dir()]
    if len(membres) > NB_FICHIERS_MAX:
        raise ErreurProjet(f"L'archive contient trop de fichiers (plus de {NB_FICHIERS_MAX}).")
    if sum(m.file_size for m in membres) > TAILLE_PROJET_MAX:
        raise ErreurProjet("L'archive décompressée est trop volumineuse (plus de 200 Mo).")
    noms = [PurePosixPath(m.filename.replace("\\", "/")) for m in membres]
    # GitHub (et beaucoup d'archives) mettent tout dans un seul dossier : on le retire
    tetes = {n.parts[0] for n in noms if len(n.parts) > 1}
    retirer = 1 if len(tetes) == 1 and all(len(n.parts) > 1 for n in noms) else 0
    for m, n in zip(membres, noms):
        parties = n.parts[retirer:]
        if not parties or n.is_absolute() or ".." in parties or ":" in parties[0] or _ignorer(parties[:-1]):
            continue
        cible = dest.joinpath(*parties)
        cible.parent.mkdir(parents=True, exist_ok=True)
        with z.open(m) as src, open(cible, "wb") as dst:
            shutil.copyfileobj(src, dst)
    return next(iter(tetes)) if retirer else None


def _enregistrer(cle, d, nom, origine, detail):
    if not any(langages.detecter(f.name) for f in d.rglob("*")):
        shutil.rmtree(d, ignore_errors=True)
        raise ErreurProjet("Aucun fichier de code reconnu n'a été trouvé dans ce projet.")
    p = Projet(cle=cle, nom=nom, origine=origine, detail=detail, racine=d)
    PROJETS[cle] = p
    return p


def importer_zip(octets, nom_fichier="projet.zip"):
    if len(octets) > TAILLE_ARCHIVE_MAX:
        raise ErreurProjet("L'archive est trop volumineuse (plus de 60 Mo).")
    cle, d = _nouveau_dossier()
    try:
        extraire_zip(octets, d)
    except Exception:
        shutil.rmtree(d, ignore_errors=True)
        raise
    return _enregistrer(cle, d, Path(nom_fichier).stem or "Projet", "Archive .zip", nom_fichier)


RE_GITHUB = re.compile(r"^(?:https?://)?(?:www\.)?github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?(?:/tree/([^?#]+))?/?(?:[?#].*)?$")


def analyser_url_github(url):
    """« https://github.com/u/depot/tree/main/src » -> ("u", "depot", "main", "src")."""
    m = RE_GITHUB.match(url.strip())
    if not m:
        raise ErreurProjet("Adresse GitHub non reconnue. Exemple : https://github.com/utilisateur/depot")
    proprio, depot, chemin = m.group(1), m.group(2), (m.group(3) or "").strip("/")
    branche, _, sous = chemin.partition("/")
    return proprio, depot, branche or None, sous or None


def telecharger(url, limite=TAILLE_ARCHIVE_MAX, delai=60):
    req = urllib.request.Request(url, headers={"User-Agent": "VeriTwin"})
    try:
        with urllib.request.urlopen(req, timeout=delai) as r:
            octets = r.read(limite + 1)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ErreurProjet("Dépôt ou branche introuvable (le dépôt doit être public).") from None
        raise ErreurProjet(f"GitHub a refusé le téléchargement (erreur {e.code}).") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ErreurProjet(f"Impossible de joindre GitHub : {getattr(e, 'reason', e)}") from None
    if len(octets) > limite:
        raise ErreurProjet("Le dépôt est trop volumineux (archive de plus de 60 Mo).")
    return octets


def importer_github(url):
    proprio, depot, branche, sous = analyser_url_github(url)
    octets = telecharger(f"https://github.com/{proprio}/{depot}/archive/{branche or 'HEAD'}.zip")
    cle, d = _nouveau_dossier()
    try:
        extraire_zip(octets, d)
        if sous:   # adresse d'un sous-dossier : on ne garde que lui
            s = d.joinpath(*PurePosixPath(sous).parts)
            if not s.is_dir() or ".." in PurePosixPath(sous).parts:
                raise ErreurProjet(f"Le dossier « {sous} » n'existe pas dans ce dépôt.")
            tmp = d.with_name(cle + "_tmp")
            s.rename(tmp)
            shutil.rmtree(d)
            tmp.rename(d)
    except Exception:
        shutil.rmtree(d, ignore_errors=True)
        raise
    detail = f"github.com/{proprio}/{depot}" + (f" ({branche})" if branche else "") + (f" /{sous}" if sous else "")
    return _enregistrer(cle, d, f"{depot}" + (f"/{sous}" if sous else ""), "GitHub", detail)


def importer_local(chemin):
    """Un dossier ou une archive .zip présents sur l'ordinateur où tourne VeriTwin (copié, jamais modifié)."""
    texte = (chemin or "").strip().strip('"').strip("'")
    if not texte:
        raise ErreurProjet("Indiquez le chemin d'un dossier ou d'une archive .zip.")
    src = Path(texte).expanduser()
    if not src.exists():
        raise ErreurProjet(f"Chemin introuvable : {texte}")
    if src.is_file():
        if src.suffix.lower() != ".zip":
            raise ErreurProjet("Le fichier doit être une archive .zip (ou indiquez un dossier).")
        p = importer_zip(src.read_bytes(), src.name)
        p.origine, p.detail = "Dossier local", str(src)
        return p
    cle, d = _nouveau_dossier()
    total, nb = 0, 0
    try:
        for f in src.rglob("*"):
            rel = f.relative_to(src)
            if _ignorer(rel.parts[:-1] if f.is_file() else rel.parts) or not f.is_file() or f.is_symlink():
                continue
            nb += 1
            total += f.stat().st_size
            if nb > NB_FICHIERS_MAX or total > TAILLE_PROJET_MAX:
                raise ErreurProjet("Le dossier est trop volumineux (plus de 200 Mo ou de 20 000 fichiers).")
            cible = d / rel
            cible.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, cible)
    except Exception:
        shutil.rmtree(d, ignore_errors=True)
        raise
    return _enregistrer(cle, d, src.name or str(src), "Dossier local", str(src))


def projet(cle):
    p = PROJETS.get(cle)
    if not p or not p.racine.is_dir():
        raise ErreurProjet("Projet introuvable : importez-le à nouveau.")
    return p


# ------------------------------------------------------------------ Analyse du code
def emplacement_import(racine, fichier):
    """Pour « src/paquet/mod.py » (avec paquet/__init__.py) : dossier à mettre dans sys.path et nom du paquet.

    Le module est chargé comme s'il faisait partie de son paquet : ses imports relatifs (« from . import x ») marchent.
    """
    dossier = (racine / fichier).parent
    paquet = []
    while dossier != racine and (dossier / "__init__.py").exists():
        paquet.insert(0, dossier.name)
        dossier = dossier.parent
    return dossier, ".".join(paquet)


def _parametres(f):
    if f.args.vararg or f.args.kwarg:
        return None
    return [a.arg for a in f.args.posonlyargs + f.args.args + f.args.kwonlyargs]


def fonctions_python(source):
    """Fonctions publiques de premier niveau d'un fichier Python : (liste, nombre d'autres fonctions ignorées)."""
    arbre = ast.parse(source)
    out, ignorees = [], 0
    for n in arbre.body:
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) or n.name.startswith("_"):
            if isinstance(n, ast.ClassDef):
                ignorees += sum(isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) for x in n.body)
            continue
        params = _parametres(n)
        if isinstance(n, ast.AsyncFunctionDef) or not params:
            ignorees += 1
            continue
        code = ast.get_source_segment(source, n) or ""
        if n.decorator_list:
            code = "\n".join(source.splitlines()[n.decorator_list[0].lineno - 1:n.end_lineno])
        sig = f"{n.name}({', '.join(params)})"
        out.append({"nom": n.name, "params": params, "types": {}, "signature": sig, "signature_typee": sig,
                    "ligne": n.lineno, "doc": ast.get_docstring(n) or "", "code": code[:6000], "classe": ""})
    return out, ignorees


RE_FICHIER_TEST = re.compile(r"(^|/)(tests?|__tests__|specs?)/|(^|/)test_[^/]*$|[._-](test|spec)\.\w+$|(^|/)conftest\.py$"
                             r"|Tests?\.(java|cs|kt)$")


def scanner(p):
    """Liste les fichiers de code du projet (tous langages) et leurs fonctions testables."""
    fichiers, nb_fonctions, ignorees, tronque = [], 0, 0, False
    stats = {}
    for f in sorted(p.racine.rglob("*")):
        rel = f.relative_to(p.racine)
        lang = langages.detecter(f.name)
        if not lang or _ignorer(rel.parts[:-1]) or not f.is_file() or f.name.startswith(".veritwin_"):
            continue
        chemin = rel.as_posix()
        st = stats.setdefault(lang, {"nb_fichiers": 0, "nb_fonctions": 0})
        st["nb_fichiers"] += 1
        if not langages.LANGAGES[lang].pris_en_charge:
            continue        # langage seulement compté (résumé affiché dans l'interface)
        entree = {"fichier": chemin, "langage": lang, "test": bool(RE_FICHIER_TEST.search(chemin)),
                  "fonctions": [], "erreur": None}
        fichiers.append(entree)
        if f.stat().st_size > TAILLE_PY_MAX:
            entree["erreur"] = "Fichier trop gros pour être analysé."
            continue
        if tronque:
            continue
        source = f.read_text(encoding="utf-8", errors="replace")
        try:
            if lang == "python":
                trouvees, n_ign = fonctions_python(source)
                ignorees += n_ign
            else:
                trouvees = [x.public() for x in langages.fonctions(source, lang)]
        except SyntaxError as e:
            entree["erreur"] = f"Erreur de syntaxe ligne {e.lineno}"
            continue
        except (RecursionError, ValueError, IndexError):
            entree["erreur"] = "Fichier impossible à analyser."
            continue
        if nb_fonctions + len(trouvees) > NB_FONCTIONS_MAX:
            trouvees, tronque = trouvees[:NB_FONCTIONS_MAX - nb_fonctions], True
        entree["fonctions"] = trouvees
        nb_fonctions += len(trouvees)
        st["nb_fonctions"] += len(trouvees)
    resume = []
    for lid, st in sorted(stats.items(), key=lambda x: -x[1]["nb_fichiers"]):
        l = langages.LANGAGES[lid]
        resume.append({"id": lid, "nom": l.nom, **st, "executable": l.executable, "raison": l.raison()})
    return {"cle": p.cle, "nom": p.nom, "origine": p.origine, "detail": p.detail, "fichiers": fichiers,
            "nb_fichiers": len(fichiers), "nb_fonctions": nb_fonctions, "nb_ignorees": ignorees, "tronque": tronque,
            "langages": resume}


def lire_fichier(p, fichier):
    """Contenu d'un fichier de code du projet (sans sortir du dossier du projet)."""
    chemin = (p.racine / fichier).resolve()
    if p.racine.resolve() not in chemin.parents or not langages.detecter(chemin.name) or not chemin.is_file():
        raise ErreurProjet(f"Fichier introuvable dans le projet : {fichier}")
    return chemin.read_text(encoding="utf-8", errors="replace")

