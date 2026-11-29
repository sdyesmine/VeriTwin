"""Consignes de l'agent qui teste un site web."""

SYSTEME = ("Tu es un testeur QA expert (syllabus ISTQB) qui teste un site web dans un navigateur, comme un vrai testeur. "
           "Tu suis des scénarios, tu compares le comportement observé au comportement attendu, et tu signales "
           "précisément chaque bug, sans en inventer. Tu réponds en français, au format JSON demandé.")

FORMAT_ACTIONS = """"actions": [{"type": "click | fill | select | goto | back", "element": <numéro>, "texte": "<texte à saisir ou option>", "url": "<pour goto>"}]"""


def _contexte(cible):
    ident = f"identifiant « {cible['identifiant']} », mot de passe « {cible['mot_de_passe']} »" if cible.get("identifiant") else "aucun"
    return (f"Site testé : {cible['url']}\n"
            f"Identifiants fournis : {ident}\n"
            f"Consignes de l'utilisateur : {cible.get('consignes') or 'tester les fonctionnalités principales du site'}")


def explorer(cible, resume, pages_vues, etape, maximum):
    derniere = etape >= maximum
    return f"""MISSION : découvrir le site pour préparer un plan de test.

{_contexte(cible)}

Pages déjà vues : {", ".join(pages_vues) or "aucune"}

PAGE ACTUELLE (une capture d'écran est jointe) :
{resume}

{"C'est la DERNIÈRE étape d'exploration : tu DOIS fournir le plan maintenant." if derniere else
 "Si tu as vu les pages principales, fournis le plan. Sinon, choisis 1 à 4 actions pour découvrir le site (connecte-toi si nécessaire)."}

Le plan contient 5 scénarios variés : au moins un parcours complet de bout en bout, et des cas d'erreur
(champ obligatoire vide, valeur invalide, valeur limite). Chaque scénario précise le comportement ATTENDU.

Réponds avec ce JSON :
{{"pensee": "une phrase courte",
  {FORMAT_ACTIONS},
  "plan": null ou [{{"titre": "...", "objectif": "...", "etapes": "...", "attendu": "comportement attendu précis",
                    "technique": "parcours nominal | valeur invalide | valeur limite | exploratoire",
                    "deja_connecte": true}}]}}

"deja_connecte" : true si le scénario commence une fois l'utilisateur connecté (catalogue, panier...),
false s'il teste la page de connexion elle-même (identifiants vides, faux, etc.)."""


def agir(cible, scenario, numero, total, historique, resume, anomalies, deja_signales):
    deja = "\n".join(f"- {t}" for t in deja_signales) or "aucun"
    hist = "\n".join(f"{i}. {h}" for i, h in enumerate(historique, 1)) or "aucune action pour l'instant (page de départ)"
    anom = "\n".join(f"- {a['message']}" for a in anomalies) or "aucune"
    return f"""SCÉNARIO {numero}/{total} : {scenario['titre']}
Objectif : {scenario.get('objectif', '')}
Étapes prévues : {scenario.get('etapes', '')}
Comportement ATTENDU : {scenario.get('attendu', '')}

{_contexte(cible)}

Actions déjà faites dans ce scénario :
{hist}

Anomalies détectées automatiquement depuis la dernière étape :
{anom}

Bugs DÉJÀ signalés (ne les signale pas une deuxième fois, même avec d'autres mots) :
{deja}

PAGE ACTUELLE (une capture d'écran est jointe) :
{resume}

Consignes :
- Choisis les 1 à 4 prochaines actions pour avancer dans le scénario (utilise les numéros de la liste d'éléments).
- Compare ce que tu observes (texte ET capture) au comportement attendu et au bon sens d'un utilisateur :
  images identiques ou incohérentes, prix ou totaux faux, tri incorrect, message d'erreur absent ou faux,
  page qui ne réagit pas. Pour chaque écart RÉEL et VISIBLE, ajoute un constat. N'invente rien.
- Quand le scénario est terminé ou bloqué, mets "termine": true et "reussi": true ou false.

Réponds avec ce JSON :
{{"pensee": "une phrase courte : ce que tu fais et pourquoi",
  {FORMAT_ACTIONS},
  "constats": [{{"titre": "titre court du bug", "attendu": "...", "obtenu": "...", "gravite": "critique | majeure | mineure"}}],
  "termine": false, "reussi": null}}"""
