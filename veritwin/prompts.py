"""Les consignes (prompts) envoyées à l'IA pour chaque rôle.

Elles sont générales : elles fonctionnent pour n'importe quelle fonction Python,
à partir de sa spécification et de sa signature.
"""
import json

from .runner import entrees_texte

SYSTEME = ("Tu es un ingénieur QA senior, expert en test logiciel (syllabus ISTQB Foundation). "
           "Tu es rigoureux, tu justifies chaque conclusion par une règle de la spécification, "
           "et tu réponds toujours en français, au format JSON demandé.")


def _numeroter(code):
    return "\n".join(f"{i:>3} | {l}" for i, l in enumerate(code.splitlines(), 1))


NOMS_LANGAGES = {"python": "Python", "javascript": "JavaScript", "typescript": "TypeScript", "java": "Java", "csharp": "C#"}


def _langage(sujet):
    return NOMS_LANGAGES.get(sujet.langage, sujet.langage)


def _precision(sujet):
    """« (Java, fonction `f`) » : rien pour Python (les consignes Python restent identiques, cache IA compris)."""
    return "" if sujet.langage == "python" else f" ({_langage(sujet)}, fonction `{sujet.fonction}`)"


def _types(sujet):
    """Pour un programme écrit dans un autre langage que Python : son langage et les types de ses paramètres."""
    if sujet.langage == "python":
        return ""
    types = ", ".join(f"{p} : {sujet.types[p]}" for p in sujet.params if sujet.types.get(p))
    texte = f"\nLe programme est écrit en {_langage(sujet)}."
    if types:
        texte += (f"\nTypes des paramètres dans le code : {types}.\nDonne des valeurs JSON compatibles avec ces types "
                  "(entier pour int, liste pour un tableau, texte d'un seul caractère pour char…).")
    return texte


def testeur(sujet):
    params = ", ".join(f'"{p}"' for p in sujet.params)
    exemple = ", ".join(f'"{p}": ...' for p in sujet.params)
    return f"""RÔLE : Testeur expert (syllabus ISTQB, chapitre IV : techniques de test).

Fonction à tester : {sujet.signature}{_types(sujet)}

Spécification :
<<<
{sujet.spec}
>>>

Conçois les tests en appliquant QUATRE techniques, puis repère les défauts de la spécification :
1. "partitions" : partitions d'équivalence (classes valides ET invalides, un représentant par classe).
2. "limites" : analyse des valeurs limites (la limite et sa voisine directe).
3. "decision" : table de décision combinant les conditions de la spécification.
4. "erreur" : estimation d'erreur : ce qu'un développeur a pu oublier (entrées invalides, vides,
   extrêmes, mauvais type, seuils inclus ou exclus, arrondis, ordre des règles...).
5. Test statique : ambiguïtés ou oublis de la spécification.

Les valeurs d'entrée sont des valeurs JSON (nombres, textes, booléens, null).
Dans "valeurs_test", donne pour CHAQUE paramètre ({params}) 5 à 15 valeurs couvrant toutes les limites :
elles seront croisées automatiquement.
Dans "cas", propose 30 à 45 cas concrets, chacun étiqueté avec sa technique.

Réponds avec ce JSON :
{{
  "regles": [{{"id": "R1", "resume": "..."}}],
  "valeurs_test": {{{exemple}}},
  "table_decision": {{
    "conditions": ["..."],
    "colonnes": [{{"valeurs": [true, false], "action": "..."}}]
  }},
  "cas": [{{"entrees": {{{exemple}}}, "technique": "limites", "intention": "..."}}],
  "ambiguites": ["..."]
}}"""


def jumeau(sujet, erreur_precedente=None):
    retour = ""
    if erreur_precedente:
        retour = f"\n\nTa version précédente ne s'exécutait pas. Erreur : {erreur_precedente}\nCorrige-la."
    autre = ""
    if sujet.langage != "python":
        autre = (f"\n- le programme d'origine est écrit en {_langage(sujet)} ; toi, tu écris en Python, mais tu reproduis "
                 f"le comportement attendu en {_langage(sujet)} (types des paramètres : "
                 f"{', '.join(f'{p} : {t}' for p, t in sujet.types.items()) or 'non précisés'}) ;\n"
                 "- quand la spécification nomme une exception (IllegalArgumentException, RangeError, ArgumentException…), "
                 "lève une exception Python portant EXACTEMENT ce nom (définis la classe, ex. "
                 "`class IllegalArgumentException(Exception): pass`) ; une liste ou un tableau se renvoie comme une liste Python")
    return f"""RÔLE : Développeur indépendant (« jumeau »).

Tu ne vois PAS le code existant. À partir de la spécification SEULE, écris ta propre implémentation.
<<<
{sujet.spec}
>>>

Contraintes :
- la fonction doit s'appeler exactement `{sujet.fonction}` et prendre les paramètres ({", ".join(sujet.params)}),
  dans cet ordre ;
- bibliothèque standard uniquement ; aucune entrée/sortie (pas de print, pas d'input) ;
- calculs exacts (pas d'erreur d'arrondi due aux nombres flottants) ;
- commente chaque règle (# R1, # R2, ...).{autre}{retour}

Réponds avec ce JSON :
{{"code": "<le code Python complet>", "choix": ["hypothèses d'interprétation que tu as faites"]}}"""


def arbitre(sujet, code_jumeau, desaccords, numero=1):
    lignes = "\n".join(
        f"#{d['id']} : {entrees_texte(d['entrees'])} -> programme = {d['programme']} | jumeau = {d['jumeau']}"
        for d in desaccords)
    return f"""RÔLE : Arbitre n°{numero} (oracle de test). Tu juges seul, sans connaître l'avis des autres arbitres.

Deux implémentations de la même spécification donnent des résultats différents.
Pour chaque désaccord, détermine QUI a raison en recalculant le résultat attendu
à la main, étape par étape, selon la spécification.

SPÉCIFICATION :
<<<
{sujet.spec}
>>>

PROGRAMME SOUS TEST{_precision(sujet)} :
{_numeroter(sujet.source)}

JUMEAU ({"écrit en Python par une IA" if sujet.langage != "python" else "écrit par une IA"} à partir de la spécification) :
{_numeroter(code_jumeau)}

DÉSACCORDS OBSERVÉS :
{lignes}

Regroupe les désaccords qui ont la MÊME cause racine en un seul défaut (une même ligne de code fautive = un seul défaut).
- "coupable" : "programme" (le programme viole la spécification), "jumeau" (le jumeau s'est trompé)
  ou "specification" (la spécification est ambiguë : les deux lectures sont défendables).
- Accuse le programme SEULEMENT si une règle écrite de la spécification est violée.
  Si l'entrée sort du domaine décrit par la spécification (type non prévu, valeur dont le
  comportement n'est pas défini) et qu'aucune règle ne dit quoi faire, le coupable est
  "specification" : ce n'est pas un bug du programme.
- "gravite" : "critique", "majeure" ou "mineure".

Réponds avec ce JSON :
{{
  "defauts": [{{
    "titre": "...", "regle": "R?", "coupable": "programme", "gravite": "majeure",
    "explication": "raisonnement court citant la règle et le calcul attendu",
    "cas": [numéros des désaccords concernés],
    "attendu_exemple": "...", "obtenu_exemple": "..."
  }}],
  "synthese": "une phrase de conclusion"
}}"""


def docteur(sujet, defauts, exemples, retour=None):
    d = [{k: x.get(k) for k in ("titre", "regle", "explication", "attendu_exemple", "obtenu_exemple")} for x in defauts]
    ex = "\n".join(f"{entrees_texte(e['entrees'])} -> attendu {e['jumeau']}, obtenu {e['programme']}" for e in exemples)
    complement = f"\n\nTA PROPOSITION PRÉCÉDENTE A ÉTÉ REJETÉE PAR LES TESTS : {retour}\nPropose une meilleure correction." if retour else ""
    return f"""RÔLE : Docteur Bug (débogage et correction).

SPÉCIFICATION :
<<<
{sujet.spec}
>>>

CODE MALADE{_precision(sujet)} :
{_numeroter(sujet.source)}

DÉFAUTS CONFIRMÉS PAR L'ARBITRE :
{json.dumps(d, ensure_ascii=False, indent=2)}

EXEMPLES DE DÉFAILLANCES :
{ex}{complement}

Pour chaque défaut, pose le diagnostic selon la chaîne ISTQB :
erreur (humaine) -> défaut (dans le code, ligne précise) -> défaillance (effet observé).
Puis propose une correction MINIMALE : modifie seulement les lignes fautives,
garde la structure, les noms et la signature `{sujet.signature}`. Ne modifie jamais un comportement correct.

Réponds avec ce JSON :
{{
  "diagnostics": [{{"defaut": "titre du défaut", "ligne": 0, "erreur": "...", "defaut_code": "...",
                   "defaillance": "...", "correction": "..."}}],
  "code_corrige": "<le code {_langage(sujet)} complet corrigé>"
}}"""
