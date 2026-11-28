# Spécification — Calcul de la moyenne et de la mention

## Fonction

`calculer_mention(note_cc, note_examen)`

- `note_cc` : note de contrôle continu, sur 20 (nombre décimal)
- `note_examen` : note de l'examen final, sur 20 (nombre décimal)

Retourne un dictionnaire `{"moyenne": <nombre>, "mention": <texte>}`.

## Règles

**R1 — Validation.** Chaque note doit être comprise entre 0 et 20 inclus. Sinon, la fonction lève l'exception `ValueError`.

**R2 — Moyenne.** La moyenne vaut **40 %** du contrôle continu et **60 %** de l'examen : `0,4 × note_cc + 0,6 × note_examen`. Elle est arrondie au centième le plus proche (0,005 arrondi au centième supérieur).

**R3 — Note éliminatoire.** Si la note d'examen est **strictement inférieure à 6**, l'étudiant est « Ajourné », quelle que soit sa moyenne.

**R4 — Mention.** Sinon, la mention dépend de la moyenne :

- moins de 10 : « Ajourné »
- de 10 inclus à 12 exclu : « Passable »
- de 12 inclus à 14 exclu : « Assez bien »
- de 14 inclus à 16 exclu : « Bien »
- 16 ou plus : « Très bien »
