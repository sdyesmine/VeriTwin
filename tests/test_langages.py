"""Mode projet multi-langages : découverte des fonctions, pilotes JavaScript / TypeScript / Java / C#,
et pipeline complet sur un projet JavaScript (programme en JS, jumeau en Python)."""
import io
import shutil
import zipfile

import pytest

from sut import catalogue
from veritwin import langages as L
from veritwin import pipeline
from veritwin import projet as P
from veritwin.runner import ErreurExecution, executer

sans = lambda outil: pytest.mark.skipif(shutil.which(outil) is None, reason=f"{outil} n'est pas installé")


def archive(fichiers):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for nom, contenu in fichiers.items():
            z.writestr("depot-main/" + nom, contenu)
    return b.getvalue()


PROJET = {
    "web/util.js": "export const TAUX = 0.2;\n",
    "web/prix.js": ('import { TAUX } from "./util.js";\n'
                    "/**\n * Prix TTC. Lève RangeError si ht < 0.\n */\n"
                    'function ttc(ht) {\n  if (ht < 0) throw new RangeError("négatif");\n  console.log("bruit");\n'
                    "  return Math.round(ht * (1 + TAUX) * 100) / 100;\n}\n"
                    "export const moyenne = (notes) => notes.reduce((a, b) => a + b, 0) / notes.length;\n"
                    "function _cache(x) { return x; }\n"),
    "web/remise.ts": "// Remise de 10 % dès 100\nexport function remise(prix: number, fidele: boolean = false): number {\n"
                     "  return prix > 100 ? prix * 0.9 : prix;\n}\n",
    "web/remise.test.js": "function testRemise(x) { return x; }\n",
    "src/main/java/com/shop/Outils.java": "package com.shop;\nclass Outils { static final double TAUX = 0.2; }\n",
    "src/main/java/com/shop/Prix.java": (
        "package com.shop;\nimport java.util.*;\n\npublic class Prix {\n"
        "    /** Prix TTC. IllegalArgumentException si ht négatif. */\n"
        "    public static double ttc(double ht) {\n"
        '        if (ht < 0) throw new IllegalArgumentException("négatif");\n'
        "        return Math.round(ht * (1 + Outils.TAUX) * 100) / 100.0;\n    }\n"
        "    public int somme(List<Integer> l, int bonus) { int s = bonus; for (int x : l) s += x; return s; }\n"
        "    public Prix(int a) { }\n    private Prix() {}\n"
        "    void rien(String... x) { }\n"
        "    static class Interne { static String cri(String s) { if (true) { return s.toUpperCase(); } return s; } }\n}\n"),
    "cs/Calc.cs": ("namespace Shop.Calc;\npublic static class Calc\n{\n"
                   "    /// <summary>Divise a par b.</summary>\n"
                   "    public static int Diviser(int a, int b) => a / b;\n"
                   "    public static List<int> Doubler(int[] t) { return t.Select(x => Aide.Fois(x, 2)).ToList(); }\n"
                   "    static void Sortie(out int x) { x = 1; }\n}\n"),
    "cs/Aide.cs": "namespace Shop.Calc;\ninternal static class Aide { public static int Fois(int a, int b) => a * b; }\n",
    "cs/Program.cs": 'Console.WriteLine("app");\n',
    "go/main.go": "package main\nfunc Somme(a int, b int) int { return a + b }\n",
    "node_modules/lib/index.js": "export function cachee(x) { return x }\n",
}


@pytest.fixture(autouse=True)
def dossier_temporaire(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "DOSSIER", tmp_path / "projets")
    P.PROJETS.clear()


@pytest.fixture
def projet():
    return P.importer_zip(archive(PROJET), "depot.zip")


def fonctions_de(scan, fichier):
    return {f["nom"]: f for x in scan["fichiers"] if x["fichier"] == fichier for f in x["fonctions"]}


# ------------------------------------------------------------------ Découverte (sans outil)
def test_detection_des_langages():
    assert L.detecter("a/b.ts") == "typescript" and L.detecter("X.java") == "java" and L.detecter("x.cs") == "csharp"
    assert L.detecter("types.d.ts") is None and L.detecter("lib.min.js") is None and L.detecter("README.md") is None


def test_masquer_garde_les_positions():
    src = 'a = "{ // pas un commentaire }"; // fin {\n/* { */ b'
    m = L.masquer(src)
    assert len(m) == len(src) and "{" not in m and m.endswith(" b")


def test_scan_multi_langages(projet):
    s = P.scanner(projet)
    js = fonctions_de(s, "web/prix.js")
    assert set(js) == {"ttc", "moyenne"}                                # pas la fonction privée _cache
    assert js["ttc"]["doc"].startswith("Prix TTC") and "console.log" in js["ttc"]["code"]
    ts = fonctions_de(s, "web/remise.ts")["remise"]
    assert ts["params"] == ["prix", "fidele"] and ts["types"] == {"prix": "number", "fidele": "boolean"}
    java = fonctions_de(s, "src/main/java/com/shop/Prix.java")
    assert set(java) == {"ttc", "somme", "cri"}                         # ni constructeurs, ni varargs
    assert java["cri"]["classe"] == "com.shop.Prix$Interne" and java["somme"]["types"]["l"] == "List<Integer>"
    cs = fonctions_de(s, "cs/Calc.cs")
    assert set(cs) == {"Diviser", "Doubler"} and cs["Doubler"]["types"] == {"t": "int[]"}   # pas de paramètre out
    assert cs["Diviser"]["classe"] == "Shop.Calc.Calc" and cs["Diviser"]["doc"] == "Divise a par b."
    tests = {x["fichier"]: x["test"] for x in s["fichiers"]}
    assert tests["web/remise.test.js"] and not tests["web/prix.js"]
    assert not any("node_modules" in x["fichier"] for x in s["fichiers"])
    go = next(l for l in s["langages"] if l["id"] == "go")
    assert go["nb_fichiers"] == 1 and not go["executable"] and "pas encore pris en charge" in go["raison"]


def test_projet_sans_code():
    with pytest.raises(P.ErreurProjet, match="Aucun fichier de code"):
        P.importer_zip(archive({"README.md": "x", "logo.png": "x"}), "vide.zip")


def test_langage_non_pris_en_charge_refuse(projet):
    with pytest.raises(ValueError, match="pas encore pris en charge"):
        catalogue.sujet_projet(projet.cle, "go/main.go", "Somme", "Fonction Somme(a, b) : renvoie a + b.")


# ------------------------------------------------------------------ Pilotes
def lancer(projet, fichier, fonction, cas, spec="Cahier des charges de test, assez long."):
    s = catalogue.sujet_projet(projet.cle, fichier, fonction, spec)
    return executer(s.source, s, [{"entrees": dict(zip(s.params, c))} for c in cas])


@sans("node")
def test_pilote_javascript(projet):
    r = lancer(projet, "web/prix.js", "ttc", [[10], [-1]])
    assert r == [{"valeur": 12}, {"exception": "RangeError", "message": "négatif"}]     # import relatif + console.log
    assert lancer(projet, "web/prix.js", "moyenne", [[[10, 20]], [[]]]) == [{"valeur": 15}, {"valeur": "nan"}]
    assert not list(projet.racine.rglob(".veritwin_*"))                                    # copie temporaire supprimée


@sans("node")
def test_pilote_typescript(projet):
    assert lancer(projet, "web/remise.ts", "remise", [[200, True], [50, False]]) == [{"valeur": 180}, {"valeur": 50}]


@sans("node")
def test_boucle_infinie_javascript(projet, monkeypatch):
    s = catalogue.sujet_projet(projet.cle, "web/prix.js", "ttc", "Cahier des charges de test, assez long.")
    with pytest.raises(ErreurExecution, match="Délai dépassé"):
        executer("function ttc(ht) { while (true) {} }\n", s, [{"entrees": {"ht": 1}}], delai=2)


@sans("javac")
def test_pilote_java(projet):
    f = "src/main/java/com/shop/Prix.java"
    r = lancer(projet, f, "ttc", [[10], [-1], ["x"]])
    assert r[0] == {"valeur": 12} and r[1]["exception"] == "IllegalArgumentException" and r[2]["exception"] == "TypeError"
    assert lancer(projet, f, "somme", [[[1, 2, 3], 4]]) == [{"valeur": 10}]            # méthode d'instance, List<Integer>
    assert lancer(projet, f, "cri", [["abc"]]) == [{"valeur": "ABC"}]                  # classe imbriquée


@sans("dotnet")
def test_pilote_csharp(projet):
    r = lancer(projet, "cs/Calc.cs", "Diviser", [[7, 2], [1, 0], [1.5, 2]])
    assert r[0] == {"valeur": 3} and r[1]["exception"] == "DivideByZeroException" and r[2]["exception"] == "TypeError"
    assert lancer(projet, "cs/Calc.cs", "Doubler", [[[1, 2]]]) == [{"valeur": [2, 4]}]   # classe d'un fichier voisin


@sans("javac")
def test_erreur_de_compilation_java(projet):
    s = catalogue.sujet_projet(projet.cle, "src/main/java/com/shop/Prix.java", "ttc", "Cahier des charges de test, assez long.")
    with pytest.raises(ErreurExecution, match="Compilation Java"):
        executer("package com.shop; public class Prix { oups }", s, [{"entrees": {"ht": 1}}])


# ------------------------------------------------------------------ Pipeline complet : programme JS, jumeau Python
class FausseIA:
    """Réponses fixes par rôle, à la place d'un vrai modèle."""
    fournisseur, modele = "test", "fausse-ia"

    def __init__(self, reponses):
        self.reponses, self.journal, self.par_role = reponses, [], {}
        self.defaut = type("M", (), {"est_demo": True})()
        self.prompts = {}

    def roles(self):
        return {}

    def demander(self, role, etape, systeme, prompt, demo=None):
        self.prompts[role] = prompt
        self.journal.append({"role": role, "etape": etape})
        return self.reponses[role]


SPEC_REMISE = "Fonction remise(prix)\nR1. Si prix est supérieur ou égal à 100, remise de 10 % : renvoyer prix * 0.9.\nR2. Sinon renvoyer prix.\n"
REMISE_BOGUEE = "export function remise(prix) {\n  return prix > 100 ? prix * 0.9 : prix;\n}\n"
REMISE_CORRIGEE = "export function remise(prix) {\n  return prix >= 100 ? prix * 0.9 : prix;\n}\n"


@sans("node")
def test_pipeline_complet_projet_javascript(monkeypatch):
    p = P.importer_zip(archive({"remise.js": REMISE_BOGUEE}), "boutique.zip")
    ia = FausseIA({
        "testeur": {"regles": [{"id": "R1", "resume": "remise dès 100"}], "valeurs_test": {"prix": [0, 50, 99, 100, 101, 200]},
                    "cas": [{"entrees": {"prix": 100}, "technique": "limites", "intention": "seuil"}], "ambiguites": []},
        "jumeau": {"code": "```python\ndef remise(prix):\n    # R1\n    return prix * 0.9 if prix >= 100 else prix\n```", "choix": []},
        "arbitre": {"defauts": [{"titre": "Seuil exclu", "regle": "R1", "coupable": "programme", "gravite": "majeure",
                                 "explication": "100 doit être remisé", "cas": [], "attendu_exemple": "90", "obtenu_exemple": "100"}],
                    "synthese": "Un défaut."},
        "docteur": {"diagnostics": [{"defaut": "Seuil exclu", "ligne": 2, "erreur": "> au lieu de >=", "defaut_code": "ligne 2",
                                     "defaillance": "pas de remise à 100"}], "code_corrige": f"```javascript\n{REMISE_CORRIGEE}```"},
    })
    monkeypatch.setattr(pipeline, "IA", lambda: ia)
    monkeypatch.setattr(pipeline, "sauvegarder", lambda *a: "rapport.json")
    evts = list(pipeline.flux_analyse(lambda: catalogue.sujet_projet(p.cle, "remise.js", "remise", SPEC_REMISE)))
    assert evts[-1]["type"] == "fin", evts[-1]
    r = next(e["data"] for e in evts if e["type"] == "synthese")
    assert r["nb_desaccords"] >= 1 and r["nb_defauts_programme"] == 1 and r["corrige"] is True
    assert "JavaScript" in ia.prompts["docteur"] and "écrit en JavaScript" in ia.prompts["testeur"]
