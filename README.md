# VeriTwin — Tests automatisés par IA

Projet de la matière **Test et vérification du logiciel** (3ᵉ année Informatique Appliquée, 2026-2027).

VeriTwin est une plateforme qui **analyse une application, génère des tests, les exécute et détecte les bugs**
en comparant le comportement réel au comportement attendu. Elle fonctionne sur deux types de cibles :

| Mode | On fournit | Ce que fait l'IA |
|---|---|---|
| **Site web** | L'adresse d'un site (et des identifiants si besoin) | Un agent pilote un vrai navigateur, explore le site, planifie des scénarios, les exécute en regardant l'écran et rapporte les bugs avec captures d'écran |
| **Code** | Une fonction Python et son cahier des charges | L'IA conçoit les cas de test, calcule le résultat attendu, compare, désigne le défaut et propose une correction vérifiée par des tests |
| **Projet** | Un dépôt GitHub public, une archive .zip ou un dossier local, en **Python, JavaScript, TypeScript, Java ou C#** | VeriTwin liste les fonctions du projet ; on en choisit une, son cahier des charges part de sa documentation (docstring, JSDoc, Javadoc, `///`), puis le pipeline « code » la teste **dans son projet**, dans son propre langage. Le jumeau reste écrit en Python : les résultats sont comparés en JSON |

## Résultats sur un vrai site

Testé sur **SauceDemo**, la boutique d'entraînement des testeurs professionnels :

| Compte | Scénarios réussis | Bugs trouvés |
|---|---|---|
| `problem_user` (version boguée) | 2 / 5 | 4 à 5 : images identiques, champ « Last Name » qui s'efface, tri inopérant, mauvais produit affiché… |
| `standard_user` (version correcte) | 5 / 5 | **0** (aucune fausse alerte) |

L'agent produit aussi un **fichier de tests pytest + Playwright** réutilisable : relancé seul, il échoue exactement sur
le bug du champ « Last Name ». C'est un vrai test de régression automatique.

## Mode « site web » : comment ça marche

1. **Découverte** : l'agent ouvre le site, se connecte et parcourt les pages principales.
2. **Plan de test** : il écrit des scénarios (parcours complet, champs vides, valeurs invalides…) avec leur comportement attendu.
3. **Exécution** : pour chaque scénario, il agit dans le navigateur et compare ce qu'il voit (texte et capture) à l'attendu.
4. **Détections automatiques, sans IA** : erreurs JavaScript, erreurs HTTP, images cassées, champs qui ne gardent pas le texte saisi.
5. **Rapport** : bugs classés par gravité, avec capture, attendu / obtenu et étapes pour reproduire, plus le script de tests.

## Lien avec le cours

Tests système et d'acceptation (Ch. II) · test statique des exigences (Ch. III) · partitions d'équivalence, valeurs limites,
table de décision, estimation d'erreur, test exploratoire (Ch. IV) · rapports de défaut (Ch. V) · outils d'automatisation (Ch. VI) ·
oracle, erreur / défaut / défaillance, tests de confirmation et de régression (Ch. I et II).

## Technologies

Python 3.11 · Playwright · Flask · pytest · Google Gemini (multimodal : il lit les captures d'écran) ou modèle local Ollama ·
interface React + TypeScript + Tailwind CSS (Vite)

## Lancer le projet

```bash
pip install -r requirements.txt
python app.py
```

Puis ouvrir http://localhost:5000. L'interface est déjà compilée dans `static/app/` : npm n'est pas nécessaire pour lancer le projet.

### Modifier l'interface (React)

Le code source de l'interface est dans `frontend/` (Vite + React + TypeScript + Tailwind CSS).

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173, avec rechargement instantané (garder python app.py lancé à côté)
npm run build    # recompile l'interface dans static/app/
``` Le mode site web utilise le navigateur Chrome déjà installé
(sinon : `python -m playwright install chromium`).

## Tests de VeriTwin lui-même

Un outil de test doit être testé : **143 tests automatisés**, sans appel réel à l'IA
ni à internet (mode démo, fausse IA et faux serveur Gemini).

```bash
pytest                                                  # environ 45 secondes
pytest --cov=veritwin --cov=sut --cov=app --cov-report=term   # avec la couverture
```

| Fichier | Ce qui est vérifié |
|---|---|
| `test_runner.py` | Comparaison des résultats (oracle), exécution isolée, boucle infinie interrompue |
| `test_conception.py` | Lecture des fonctions, valeurs limites, hasard reproductible, fusion des cas |
| `test_exemples.py` | Chaque bug injecté est réellement observable ; le jumeau de démonstration est conforme |
| `test_pipeline.py` | Pipeline complet du mode code : aucune fausse alerte, bugs trouvés et corrigés |
| `test_web.py` | Navigateur sur une page piège : champ qui efface la saisie, image cassée, erreur JavaScript |
| `test_agent_web.py` | Agent web complet avec une IA simulée : plan, actions, bugs sans doublon, script généré |
| `test_llm.py` | Accès à Gemini et Ollama : captures envoyées, cache, nouvel essai après quota dépassé |
| `test_projet.py` | Mode projet : import .zip / dossier / GitHub simulé, archive piégée (« ../ »), fonctions trouvées, import relatif exécuté |
| `test_langages.py` | Fonctions trouvées en JS / TS / Java / C#, pilotes de chaque langage, pipeline complet sur un projet JavaScript |
| `test_fournisseurs.py`, `test_serveur.py` | Configuration des modèles et API du serveur |

## Choisir le modèle d'IA

Tout le projet passe par une interface unique (`veritwin/fournisseurs/`) : pour changer de modèle,
on modifie **seulement le fichier `.env`**, jamais le code.

1. Copier `.env.example` en `.env`
2. Choisir le fournisseur et mettre la clé :

```ini
VERITWIN_FOURNISSEUR=gemini      # ou ollama, demo
GEMINI_API_KEY=...
```

3. Vérifier que le modèle répond : `python verifier_ia.py`

| Fournisseur | Type | Modèle par défaut |
|---|---|---|
| `gemini` | Cloud (Google) | gemini-3.5-flash-lite |
| `ollama` | **Local** (sur le PC) | qwen2.5-coder:7b |
| `demo` | Hors ligne | réponses préenregistrées (mode code seulement) |

Les réponses de l'IA sont gardées en cache : une démonstration déjà faite se rejoue plus vite et sans consommer de quota.

## Structure

```
app.py                  serveur web
veritwin/web/           mode site web : navigateur piloté, agent, consignes, script de tests
veritwin/               mode code : testeur, jumeau, arbitre, docteur, exécution isolée
veritwin/projet.py      mode projet : import GitHub / .zip / dossier, liste des fonctions
veritwin/langages.py    langages du mode projet ; pilotes dans veritwin/pilotes/ (JS/TS, Java, C#)
veritwin/fournisseurs/  accès aux modèles d'IA (Gemini, Ollama, démo)
sut/exemples/           programmes d'exemple du mode code, avec bugs injectés
static/                 interface web
```

### Langages du mode projet

| Langage | Outil nécessaire | Ce qui est testé |
|---|---|---|
| Python | (aucun) | fonctions de premier niveau |
| JavaScript, TypeScript | Node.js 22.6 ou plus récent | fonctions de premier niveau, exportées ou non |
| Java | JDK 17 ou plus récent (`javac`) | méthodes statiques ou d'instance (constructeur sans argument), classes imbriquées ; les `.jar` du projet sont ajoutés |
| C# | SDK .NET 8 ou plus récent | méthodes statiques ou d'instance ; les classes des fichiers voisins sont compilées avec |

Les autres langages (Go, Rust, C, C++, PHP, Ruby…) sont détectés et signalés, mais pas encore exécutés.

Testez uniquement des sites que vous avez le droit de tester.
