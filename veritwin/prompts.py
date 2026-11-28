"""Les consignes (prompts) envoyées à l'IA pour chaque rôle."""
import json

SYSTEME = ("Tu es un ingénieur QA senior, expert en test logiciel (syllabus ISTQB Foundation). "
           "Tu es rigoureux, tu justifies chaque conclusion par une règle de la spécification, "
           "et tu réponds toujours en français, au format JSON demandé.")


def _numeroter(code):
    return "\n".join(f"{i:>3} | {l}" for i, l in enumerate(code.splitlines(), 1))


def testeur(spec):
    return f"""RÔLE : Testeur expert (syllabus ISTQB, chapitre IV : techniques de test).

Voici la spécification d'une fonction :
<<<
{spec}
>>>

Conçois les tests en appliquant QUATRE techniques, puis repère les défauts de la spécification :
1. "partitions" : partitions d'équivalence (classes valides ET invalides, un représentant par classe).
2. "limites" : analyse des valeurs limites (la limite et sa voisine directe, au centime près).
3. "decision" : table de décision combinant les conditions (total >= 100, vip, nb_articles >= 10).
4. "erreur" : estimation d'erreur : ce qu'un développeur a pu oublier (entrées invalides, extrêmes,
   montants qui deviennent négatifs, arrondis, seuils évalués avant/après remise...).
5. Test statique : ambiguïtés ou oublis de la spécification.

Dans "valeurs_test", donne 10 à 16 valeurs de total (2 décimales max) couvrant toutes les limites,
y compris des totaux qui passent juste sous 50 € APRÈS remise et des valeurs sensibles à l'arrondi,
et 4 à 7 valeurs de nb_articles : elles seront croisées automatiquement.
Dans "cas", propose 30 à 45 cas concrets, chacun étiqueté avec sa technique.

Réponds avec ce JSON :
{{
  "regles": [{{"id": "R1", "resume": "..."}}],
  "partitions": [{{"variable": "total", "classe": "...", "valide": true, "representant": "..."}}],
  "valeurs_limites": [{{"variable": "total", "regle": "R2", "valeurs": [99.99, 100], "justification": "..."}}],
  "table_decision": {{
    "conditions": ["total >= 100", "client VIP", "nb_articles >= 10"],
    "colonnes": [{{"valeurs": [true, false, false], "action": "remise 10 %"}}]
  }},
  "valeurs_test": {{"total": [], "nb_articles": [], "vip": [true, false]}},
  "cas": [{{"total": 100, "nb_articles": 1, "vip": false, "technique": "limites", "intention": "..."}}],
  "ambiguites": ["..."]
}}"""


def jumeau(spec, erreur_precedente=None):
    retour = ""
    if erreur_precedente:
        retour = f"\n\nTa version précédente ne s'exécutait pas. Erreur : {erreur_precedente}\nCorrige-la."
    return f"""RÔLE : Développeur indépendant (« jumeau »).

Tu ne vois PAS le code existant. À partir de la spécification SEULE, écris ta propre implémentation.
<<<
{spec}
>>>

Contraintes :
- une fonction `calculer_prix(total, nb_articles, vip)` ; bibliothèque standard uniquement ;
- aucune entrée/sortie (pas de print, pas d'input) ;
- calculs exacts (pas d'erreur d'arrondi flottant) ;
- commente chaque règle (# R1, # R2, ...).{retour}

Réponds avec ce JSON :
{{"code": "<le code Python complet>", "choix": ["hypothèses d'interprétation que tu as faites"]}}"""


def arbitre(spec, source_programme, code_jumeau, desaccords):
    lignes = "\n".join(
        f"#{d['id']} : total={d['total']}, nb_articles={d['nb_articles']}, vip={d['vip']} "
        f"-> programme = {d['programme']} | jumeau = {d['jumeau']}" for d in desaccords)
    return f"""RÔLE : Arbitre (oracle de test).

Deux implémentations de la même spécification donnent des résultats différents.
Pour chaque désaccord, détermine QUI a raison en recalculant le résultat attendu
à la main, étape par étape, selon la spécification.

SPÉCIFICATION :
<<<
{spec}
>>>

PROGRAMME SOUS TEST :
{_numeroter(source_programme)}

JUMEAU (écrit par une IA à partir de la spécification) :
{_numeroter(code_jumeau)}

DÉSACCORDS OBSERVÉS :
{lignes}

Regroupe les désaccords qui ont la MÊME cause racine en un seul défaut.
- "coupable" : "programme" (le programme viole la spécification), "jumeau" (le jumeau s'est trompé)
  ou "specification" (la spécification est ambiguë : les deux lectures sont défendables).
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


def docteur(spec, source, defauts, exemples, retour=None):
    d = [{k: x.get(k) for k in ("titre", "regle", "explication", "attendu_exemple", "obtenu_exemple")} for x in defauts]
    ex = "\n".join(f"total={e['total']}, nb_articles={e['nb_articles']}, vip={e['vip']} -> attendu {e['jumeau']}, "
                   f"obtenu {e['programme']}" for e in exemples)
    complement = f"\n\nTA PROPOSITION PRÉCÉDENTE A ÉTÉ REJETÉE PAR LES TESTS : {retour}\nPropose une meilleure correction." if retour else ""
    return f"""RÔLE : Docteur Bug (débogage et correction).

SPÉCIFICATION :
<<<
{spec}
>>>

CODE MALADE :
{_numeroter(source)}

DÉFAUTS CONFIRMÉS PAR L'ARBITRE :
{json.dumps(d, ensure_ascii=False, indent=2)}

EXEMPLES DE DÉFAILLANCES :
{ex}{complement}

Pour chaque défaut, pose le diagnostic selon la chaîne ISTQB :
erreur (humaine) -> défaut (dans le code, ligne précise) -> défaillance (effet observé).
Puis propose une correction MINIMALE : modifie seulement les lignes fautives,
garde la structure, les noms et la signature. Ne modifie jamais un comportement correct.

Réponds avec ce JSON :
{{
  "diagnostics": [{{"defaut": "titre du défaut", "ligne": 0, "erreur": "...", "defaut_code": "...",
                   "defaillance": "...", "correction": "..."}}],
  "code_corrige": "<le code Python complet corrigé>"
}}"""
