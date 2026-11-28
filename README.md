# VeriTwin — L'IA qui trouve, explique et répare les bugs

Projet de la matière **Test et vérification du logiciel** (3ᵉ année Informatique Appliquée, 2026-2027).

> 🚧 Projet en cours de construction.

## L'idée

1. 🧮 **Testeur IA** : lit le cahier des charges et choisit les cas de test (partitions d'équivalence, valeurs limites, table de décision, estimation d'erreur).
2. 👯 **Jumeau IA** : réécrit le programme à partir du cahier des charges seul, pour fournir le résultat attendu (problème de l'oracle).
3. ▶️ **Exécution différentielle** : programme et jumeau sont comparés sur des centaines de cas.
4. ⚖️ **Arbitre IA** : décide qui a tort à chaque désaccord et regroupe les désaccords en défauts.
5. 🩺 **Docteur IA** : diagnostic (erreur → défaut → défaillance), correction, puis tests de confirmation et de régression.
6. 📄 **Rapport de test**.

## Technologies

Python 3.11 · Flask · pytest · API Gemini (ou modèle local) · HTML/CSS/JavaScript

## Lancer le projet

```bash
pip install -r requirements.txt
python app.py
```

Puis ouvrir http://localhost:5000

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
| `demo` | Hors ligne | réponses préenregistrées |

Sans fichier `.env`, VeriTwin démarre en **mode démo**.
L'architecture permet d'ajouter un autre fournisseur en écrivant un seul adaptateur dans `veritwin/fournisseurs/`.
On peut aussi attribuer un modèle différent à chaque rôle (`VERITWIN_MODELE_JUMEAU=ollama:qwen2.5-coder:7b`).
