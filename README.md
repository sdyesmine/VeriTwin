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
