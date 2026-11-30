"""Les langages que VeriTwin sait tester, au-delà de Python.

Pour chaque langage :
- la DÉCOUVERTE des fonctions testables dans le code source (nom, paramètres, types, commentaire) ;
- l'EXÉCUTION de la fonction sur les cas de test, par un « pilote » écrit dans ce langage (dossier pilotes/),
  qui renvoie les résultats en JSON, dans le même format que child_runner.py.

Le jumeau, lui, est toujours écrit en Python : les résultats sont comparés en JSON, quel que soit le langage.
Un langage sans outil installé (node, javac, dotnet…) est détecté, mais ses fonctions ne peuvent pas être lancées.
"""
import functools
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

PILOTES = Path(__file__).with_name("pilotes")
MARQUEUR = "__VERITWIN__"


class ErreurLangage(Exception):
    pass


@dataclass
class Langage:
    id: str
    nom: str
    extensions: tuple
    outils: tuple = ()          # commandes nécessaires (toutes)
    pris_en_charge: bool = True  # VeriTwin a un pilote pour ce langage
    installer: str = ""

    def manquants(self):
        return [o for o in self.outils if shutil.which(o) is None]

    @property
    def executable(self):
        return self.pris_en_charge and not self.manquants()

    def raison(self):
        if not self.pris_en_charge:
            return f"{self.nom} n'est pas encore pris en charge par VeriTwin."
        m = self.manquants()
        return f"Outil manquant : {', '.join(m)}. {self.installer}".strip() if m else None


LANGAGES = {l.id: l for l in [
    Langage("python", "Python", (".py",)),
    Langage("javascript", "JavaScript", (".js", ".mjs", ".cjs", ".jsx"), ("node",), installer="Installez Node.js (nodejs.org)."),
    Langage("typescript", "TypeScript", (".ts", ".mts", ".cts"), ("node",), installer="Installez Node.js 22.6 ou plus récent (nodejs.org)."),
    Langage("java", "Java", (".java",), ("javac", "java"), installer="Installez un JDK 17 ou plus récent (adoptium.net)."),
    Langage("csharp", "C#", (".cs",), ("dotnet",), installer="Installez le SDK .NET 8 ou plus récent (dot.net)."),
    Langage("go", "Go", (".go",), ("go",), False),
    Langage("rust", "Rust", (".rs",), ("cargo",), False),
    Langage("c", "C", (".c", ".h"), ("gcc",), False),
    Langage("cpp", "C++", (".cpp", ".cc", ".cxx", ".hpp", ".hh"), ("g++",), False),
    Langage("php", "PHP", (".php",), ("php",), False),
    Langage("ruby", "Ruby", (".rb",), ("ruby",), False),
    Langage("kotlin", "Kotlin", (".kt", ".kts"), ("kotlinc",), False),
    Langage("swift", "Swift", (".swift",), ("swift",), False),
    Langage("dart", "Dart", (".dart",), ("dart",), False),
    Langage("scala", "Scala", (".scala",), ("scala",), False),
    Langage("lua", "Lua", (".lua",), ("lua",), False),
    Langage("r", "R", (".r", ".R"), ("Rscript",), False),
]}
PAR_EXTENSION = {e.lower(): l.id for l in LANGAGES.values() for e in l.extensions}


def detecter(chemin):
    """Langage d'un fichier d'après son extension (None si ce n'est pas du code reconnu)."""
    p = str(chemin).lower()
    if p.endswith(".d.ts") or p.endswith(".min.js"):
        return None
    return PAR_EXTENSION.get(Path(p).suffix)


# ================================================================== Découverte des fonctions
@dataclass
class Fonction:
    nom: str
    params: list
    types: dict = field(default_factory=dict)   # paramètre -> type écrit dans le code (langages typés)
    ligne: int = 1
    doc: str = ""
    code: str = ""
    classe: str = ""        # Java / C# : nom complet de la classe (avec paquet / espace de noms)

    def public(self):
        sig = ", ".join(f"{p}: {self.types[p]}" if self.types.get(p) else p for p in self.params)
        return {"nom": self.nom, "params": self.params, "types": self.types, "ligne": self.ligne, "doc": self.doc,
                "code": self.code[:6000], "classe": self.classe, "signature": f"{self.nom}({', '.join(self.params)})",
                "signature_typee": f"{self.nom}({sig})"}


def masquer(source, diese=False):
    """Remplace commentaires et textes par des espaces (mêmes positions, mêmes lignes) pour analyser la structure."""
    out, i, n = list(source), 0, len(source)

    def blanc(a, b):
        for k in range(a, b):
            if out[k] != "\n":
                out[k] = " "
    while i < n:
        c = source[i]
        if source.startswith("//", i) or (diese and c == "#"):
            j = source.find("\n", i)
            j = n if j < 0 else j
            blanc(i, j)
            i = j
        elif source.startswith("/*", i):
            j = source.find("*/", i + 2)
            j = n if j < 0 else j + 2
            blanc(i, j)
            i = j
        elif c in "\"'`":
            if source.startswith('"""', i):        # bloc de texte Java / C# 11
                j = source.find('"""', i + 3)
                j = n if j < 0 else j + 3
            else:
                j = i + 1
                while j < n and source[j] != c:
                    if source[j] == "\\":
                        j += 1
                    elif source[j] == "\n" and c != "`":
                        break
                    j += 1
                j = min(n, j + 1)
            blanc(i + 1, j - 1)
            i = j
        else:
            i += 1
    return "".join(out)


def fermeture(masque, ouvrante):
    """Position de l'accolade qui ferme celle située en `ouvrante`."""
    prof = 0
    for k in range(ouvrante, len(masque)):
        if masque[k] == "{":
            prof += 1
        elif masque[k] == "}":
            prof -= 1
            if prof == 0:
                return k
    return len(masque) - 1


def _profondeurs(masque):
    prof, out = 0, [0] * (len(masque) + 1)
    for k, ch in enumerate(masque):
        out[k] = prof
        if ch == "{":
            prof += 1
        elif ch == "}":
            prof -= 1
    out[len(masque)] = prof
    return out


def _decouper(params):
    """Sépare « a: Map<string, number>, b = [1, 2] » au niveau des virgules de premier niveau."""
    morceaux, prof, cour = [], 0, ""
    for ch in params:
        if ch in "<([{":
            prof += 1
        elif ch in ">)]}":
            prof -= 1
        if ch == "," and prof == 0:
            morceaux.append(cour)
            cour = ""
        else:
            cour += ch
    if cour.strip():
        morceaux.append(cour)
    return [m.strip() for m in morceaux if m.strip()]


def _doc_avant(source, pos):
    """Commentaire de documentation juste au-dessus (/** ... */, /// ..., // ...)."""
    avant = source[:pos].rstrip()
    lignes = avant.splitlines()
    # on saute les annotations / attributs ([Fact], @Override…)
    while lignes and re.match(r"^\s*(@\w|\[)", lignes[-1]):
        lignes.pop()
    avant = "\n".join(lignes).rstrip()
    m = re.search(r"/\*\*(.*?)\*/\s*$", avant, re.S)
    if m:
        texte = "\n".join(re.sub(r"^\s*\*\s?", "", l) for l in m.group(1).splitlines())
    else:
        bloc = []
        for l in reversed(avant.splitlines()):
            s = l.strip()
            if not s.startswith("//"):
                break
            bloc.insert(0, re.sub(r"^///?\s?", "", s))
        texte = "\n".join(bloc)
    texte = re.sub(r"</?(summary|remarks|returns|para|c|code)>", "", texte)
    texte = re.sub(r'<param name="(\w+)">', r"\1 : ", texte).replace("</param>", "")
    texte = re.sub(r'<exception cref="([\w.]+)">', r"Exception \1 : ", texte).replace("</exception>", "")
    return texte.strip()


def _ligne(source, pos):
    return source.count("\n", 0, pos) + 1


def _debut_ligne(source, pos):
    return source.rfind("\n", 0, pos) + 1


# ------------------------------------------------------------------ JavaScript / TypeScript
RE_JS = [
    re.compile(r"^[ \t]*(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*(?:<[^>(]*>)?\s*\(", re.M),
    re.compile(r"^[ \t]*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*(?::[^=]+)?=\s*(?:async\s+)?(?:function\b[^(]*\(|(?:<[^>(]*>)?\s*\((?=[^)]*\)\s*(?::[^=]+)?=>))", re.M),
]


def _parenthese_fermante(masque, ouvrante):
    prof = 0
    for k in range(ouvrante, len(masque)):
        if masque[k] == "(":
            prof += 1
        elif masque[k] == ")":
            prof -= 1
            if prof == 0:
                return k
    return -1


def fonctions_js(source):
    masque = masquer(source)
    prof = _profondeurs(masque)
    vus, out = set(), []
    for rx in RE_JS:
        for m in rx.finditer(masque):
            nom = m.group(1)
            if nom in vus or nom.startswith("_") or prof[m.start(1)] != 0:
                continue
            ouv = m.end() - 1
            ferm = _parenthese_fermante(masque, ouv)
            if ferm < 0:
                continue
            params, types = [], {}
            ok = True
            for p in _decouper(source[ouv + 1:ferm]):
                p = re.sub(r"=.*$", "", p, flags=re.S).strip()
                if p.startswith(("...", "{", "[")) or p.startswith("this"):
                    ok = False
                    break
                nom_p, _, typ = p.partition(":")
                nom_p = nom_p.strip().rstrip("?")
                if not re.fullmatch(r"[A-Za-z_$][\w$]*", nom_p):
                    ok = False
                    break
                params.append(nom_p)
                if typ.strip():
                    types[nom_p] = " ".join(typ.split())
            if not ok or not params:
                continue
            # fin de la fonction : accolade du corps, ou fin d'instruction pour « => expression »
            suite = masque.find("{", ferm)
            fleche = masque.find("=>", ferm)
            if fleche >= 0 and (suite < 0 or fleche < suite) and masque[fleche + 2:].lstrip()[:1] != "{":
                fin = masque.find(";", fleche)
                fin = len(source) if fin < 0 else fin + 1
            else:
                fin = fermeture(masque, suite) + 1 if suite >= 0 else ferm + 1
            debut = _debut_ligne(source, m.start(1))
            vus.add(nom)
            out.append(Fonction(nom, params, types, _ligne(source, m.start(1)), _doc_avant(source, debut), source[debut:fin]))
    return sorted(out, key=lambda f: f.ligne)


# ------------------------------------------------------------------ Java / C#
MOTS_CLES = {"if", "for", "while", "switch", "catch", "return", "new", "else", "throw", "do", "try", "using", "lock",
             "foreach", "synchronized", "yield", "await", "case", "default", "public", "private", "protected", "static",
             "final", "internal", "class", "interface", "enum", "record", "struct", "nameof", "typeof", "sizeof", "base",
             "this", "super", "get", "set", "init", "fixed", "checked", "unchecked", "when", "where", "operator"}
RE_TYPE = re.compile(r"\b(class|interface|enum|record|struct)\s+([A-Za-z_]\w*)")
RE_METHODE = re.compile(
    r"(?<![\w.])((?:[A-Za-z_][\w.]*\s*(?:<[^;{}()]*?>)?(?:\s*\[\s*\])*\??)\s+)([A-Za-z_]\w*)\s*(?:<[^;{}()]*?>)?\s*\(([^()]*)\)"
    r"\s*(?:throws\s+[\w.,\s]+)?\s*(?:where\s+[^{;]+)?(\{|=>)")


def _types_englobants(masque, langage):
    """Liste (ouvrante, fermante, nom complet) des classes, avec paquet (Java) ou espace de noms (C#)."""
    espaces = []
    if langage == "java":
        m = re.search(r"^\s*package\s+([\w.]+)\s*;", masque, re.M)
        prefixe_global = m.group(1) + "." if m else ""
    else:
        prefixe_global = ""
        m = re.search(r"^\s*namespace\s+([\w.]+)\s*;", masque, re.M)
        if m:
            prefixe_global = m.group(1) + "."
        for n in re.finditer(r"\bnamespace\s+([\w.]+)\s*\{", masque):
            ouv = n.end() - 1
            espaces.append((ouv, fermeture(masque, ouv), n.group(1)))
    types = []
    for t in RE_TYPE.finditer(masque):
        ouv = masque.find("{", t.end())
        pv = masque.find(";", t.end())
        if ouv < 0 or (0 <= pv < ouv and t.group(1) != "record"):
            continue
        types.append([ouv, fermeture(masque, ouv), t.group(2), t.start()])
    noms = []
    for ouv, ferm, nom, debut in types:
        parents = [x for x in types if x[0] < debut and ferm <= x[1] and x[0] != ouv]
        chaine = [p[2] for p in sorted(parents)] + [nom]
        ns = [e[2] for e in sorted(espaces) if e[0] < debut <= e[1]]
        prefixe = prefixe_global + "".join(x + "." for x in ns)
        sep = "$" if langage == "java" else "+"
        noms.append((ouv, ferm, prefixe + sep.join(chaine), nom))
    return noms


def fonctions_typees(source, langage):
    masque = masquer(source)
    prof = _profondeurs(masque)
    classes = _types_englobants(masque, langage)
    out, vus = [], set()
    for m in RE_METHODE.finditer(masque):
        type_retour, nom, brut = m.group(1).strip(), m.group(2), m.group(3)
        dernier_mot = type_retour.split()[-1] if type_retour.split() else ""
        if nom in MOTS_CLES or dernier_mot in MOTS_CLES or type_retour in MOTS_CLES:
            continue
        englobantes = [c for c in classes if c[0] < m.start() < c[1]]
        if not englobantes:
            continue
        classe = max(englobantes, key=lambda c: c[0])
        if nom == classe[3] or prof[m.start(2)] != prof[classe[0]] + 1:
            continue   # constructeur, ou fonction locale dans une méthode
        params, types, ok = [], {}, True
        for p in _decouper(source[m.start(3):m.end(3)]):
            p = re.sub(r"@\w+(\([^)]*\))?\s*|^(?:\s*\[[^\]]*\])+\s*(?=\w)", "", p)   # annotations / attributs [X]
            p = re.sub(r"=.*$", "", p, flags=re.S).strip()                          # valeur par défaut (C#)
            mots = p.split()
            if not mots or "..." in p or mots[0] in ("ref", "out", "params") or (len(mots) > 1 and mots[-2] == "out"):
                ok = False
                break
            mots = [w for w in mots if w not in ("final", "in", "this", "scoped", "readonly")]
            if len(mots) < 2:
                ok = False
                break
            nom_p = mots[-1]
            params.append(nom_p)
            types[nom_p] = " ".join(mots[:-1])
        if not ok or not params:
            continue
        cle = (classe[2], nom, len(params))
        if cle in vus:
            continue    # surcharge : on garde la première
        vus.add(cle)
        if m.group(4) == "{":
            fin = fermeture(masque, m.end() - 1) + 1
        else:
            fin = masque.find(";", m.end())
            fin = len(source) if fin < 0 else fin + 1
        # début : la ligne de la déclaration (modificateurs compris)
        debut = _debut_ligne(source, m.start(1))
        out.append(Fonction(nom, params, types, _ligne(source, m.start(2)), _doc_avant(source, debut), source[debut:fin], classe[2]))
    return out


def fonctions(source, langage):
    if langage in ("javascript", "typescript"):
        return fonctions_js(source)
    if langage in ("java", "csharp"):
        return fonctions_typees(source, langage)
    return []


def trouver(source, langage, nom):
    for f in fonctions(source, langage):
        if f.nom == nom:
            return f
    raise ErreurLangage(f"La fonction « {nom} » est introuvable dans le code.")


# ================================================================== Exécution
def _lancer(commande, entree, delai, cwd, quoi="Exécution"):
    try:
        p = subprocess.run(commande, input=entree, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=delai, cwd=cwd)
    except subprocess.TimeoutExpired:
        raise ErreurLangage(f"Délai dépassé ({delai} s) pendant : {quoi.lower()}. Boucle infinie probable.") from None
    except FileNotFoundError:
        raise ErreurLangage(f"Commande introuvable : {commande[0]}") from None
    return p


def _reponse(p):
    lignes = [l for l in p.stdout.splitlines() if l.startswith(MARQUEUR)]
    if not lignes:
        raise ErreurLangage((p.stderr or p.stdout).strip()[-800:] or "Le pilote n'a rien renvoyé.")
    data = json.loads(lignes[-1][len(MARQUEUR):])
    if "erreur_chargement" in data:
        raise ErreurLangage(data["erreur_chargement"])
    return data["resultats"]


def _demande(sujet, cas):
    return json.dumps({"cas": [[c["entrees"].get(p) for p in sujet.params] for c in cas]})


def _js(source, sujet, cas, delai):
    """Copie du fichier testé, posée à côté de l'original (ses imports relatifs marchent), qui expose la fonction."""
    ctx = sujet.contexte
    original = Path(ctx["racine"]) / ctx["fichier"]
    copie = original.with_name(f".veritwin_{secrets.token_hex(4)}{original.suffix}")
    expose = f"\n;globalThis.__veritwin__ = (typeof {sujet.fonction} === 'function') ? {sujet.fonction} : undefined;\n"
    copie.write_text(source + expose, encoding="utf-8")
    try:
        cmd = ["node", "--no-warnings"]
        if sujet.langage == "typescript":
            cmd.append("--experimental-strip-types")
        p = _lancer(cmd + [str(PILOTES / "pilote.mjs"), str(copie), sujet.fonction], _demande(sujet, cas), delai, ctx["racine"])
        return _reponse(p)
    finally:
        copie.unlink(missing_ok=True)


def _racine_java(racine, fichier, source):
    """Dossier racine des sources Java : chemin du fichier moins son paquet (src/main/java pour Maven…)."""
    m = re.search(r"^\s*package\s+([\w.]+)\s*;", masquer(source), re.M)
    dossier = (Path(racine) / fichier).parent
    for _ in (m.group(1).split(".") if m else []):
        dossier = dossier.parent
    return dossier, (m.group(1).replace(".", "/") if m else "")


def _java(source, sujet, cas, delai):
    ctx = sujet.contexte
    racine_src, chemin_paquet = _racine_java(ctx["racine"], ctx["fichier"], source)
    jars = [str(j) for j in list(Path(ctx["racine"]).rglob("*.jar"))[:200]]
    with tempfile.TemporaryDirectory() as d:
        src, out = Path(d) / "src", Path(d) / "out"
        cible = src / chemin_paquet / Path(ctx["fichier"]).name
        cible.parent.mkdir(parents=True)
        cible.write_text(source, encoding="utf-8")
        shutil.copy(PILOTES / "Pilote.java", src / "Pilote.java")
        sep = os.pathsep
        cmd = ["javac", "-nowarn", "-encoding", "UTF-8", "-d", str(out), "-sourcepath", f"{src}{sep}{racine_src}",
               "-proc:none"]
        if jars:
            cmd += ["-cp", sep.join(jars)]
        p = _lancer(cmd + [str(cible), str(src / "Pilote.java")], "", 180, d, "Compilation Java")
        if p.returncode != 0:
            raise ErreurLangage("Compilation Java impossible :\n" + (p.stderr or p.stdout).strip()[-800:])
        cp = sep.join([str(out)] + jars)
        p = _lancer(["java", "-Dfile.encoding=UTF-8", "-Dstdout.encoding=UTF-8", "-cp", cp, "Pilote",
                     sujet.contexte["classe"], sujet.fonction, str(len(sujet.params))],
                    _demande(sujet, cas), delai, ctx["racine"])
        return _reponse(p)


@functools.lru_cache(maxsize=1)
def version_dotnet():
    """Version majeure du SDK .NET installé (10 pour 10.0.201) : le projet temporaire la cible."""
    p = subprocess.run(["dotnet", "--version"], capture_output=True, text=True, timeout=60)
    m = re.match(r"(\d+)\.", p.stdout.strip())
    return m.group(1) if m else "8"


RE_CS_AUTONOME =re.compile(r"^\s*(?:using[^;]*;\s*)*(?:\[[^\]]*\]\s*)*(?:namespace\b|(?:(?:public|internal|static|sealed|abstract|partial|file|readonly)\s+)*(?:class|record|struct|interface|enum)\b)")


def _csharp(source, sujet, cas, delai):
    ctx = sujet.contexte
    original = Path(ctx["racine"]) / ctx["fichier"]
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "cible.cs").write_text(source, encoding="utf-8")
        shutil.copy(PILOTES / "Pilote.cs", d / "Pilote.cs")
        inclus = ["cible.cs", "Pilote.cs"]
        # fichiers voisins du même dossier (classes utilisées par la fonction), sauf points d'entrée
        for i, f in enumerate(sorted(original.parent.glob("*.cs"))[:200]):
            if f == original:
                continue
            texte = f.read_text(encoding="utf-8", errors="replace")
            m = masquer(texte)
            if "Main(" in m or not RE_CS_AUTONOME.match(m):
                continue
            (d / f"voisin{i}.cs").write_text(texte, encoding="utf-8")
            inclus.append(f"voisin{i}.cs")
        compile_items = "".join(f'<Compile Include="{x}" />' for x in inclus)
        (d / "veritwin.csproj").write_text(
            '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
            f'<TargetFramework>net{version_dotnet()}.0</TargetFramework>'
            '<ImplicitUsings>enable</ImplicitUsings><Nullable>disable</Nullable><LangVersion>latest</LangVersion>'
            '<EnableDefaultCompileItems>false</EnableDefaultCompileItems><StartupObject>VeriTwinPilote</StartupObject>'
            '<AllowUnsafeBlocks>true</AllowUnsafeBlocks><TreatWarningsAsErrors>false</TreatWarningsAsErrors>'
            '<NoWarn>$(NoWarn);CS0105;CS8632</NoWarn></PropertyGroup>'
            f'<ItemGroup>{compile_items}</ItemGroup></Project>', encoding="utf-8")
        p = _lancer(["dotnet", "build", "-nologo", "-v", "q", "-clp:ErrorsOnly", "-o", "out"], "", 240, d, "Compilation C#")
        if p.returncode != 0:
            erreurs = [l for l in p.stdout.splitlines() if "error" in l.lower()]
            raise ErreurLangage("Compilation C# impossible :\n" + "\n".join(dict.fromkeys(erreurs)).strip()[-800:])
        p = _lancer(["dotnet", str(d / "out" / "veritwin.dll"), sujet.contexte["classe"], sujet.fonction,
                     str(len(sujet.params))], _demande(sujet, cas), delai, ctx["racine"])
        return _reponse(p)


EXECUTEURS = {"javascript": _js, "typescript": _js, "java": _java, "csharp": _csharp}


def executer(source, sujet, cas, delai=30):
    lang = LANGAGES[sujet.langage]
    if not lang.executable:
        raise ErreurLangage(lang.raison())
    return EXECUTEURS[sujet.langage](source, sujet, cas, delai)
