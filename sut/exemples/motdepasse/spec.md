# Spécification — Évaluation d'un mot de passe

## Fonction

`evaluer_mot_de_passe(mot_de_passe)`

- `mot_de_passe` : le mot de passe saisi par l'utilisateur (texte)

Retourne un dictionnaire `{"valide": <booléen>, "force": <texte>}`.

## Règles

**R1 — Type.** Si `mot_de_passe` n'est pas une chaîne de caractères, la fonction lève l'exception `ValueError`.

**R2 — Composition.** Un mot de passe est valide s'il contient **entre 8 et 64 caractères inclus**, **au moins une majuscule**, **au moins une minuscule** et **au moins un chiffre**.

**R3 — Espaces.** Un mot de passe contenant **un espace, à n'importe quelle position**, est invalide.

**R4 — Force.**

- mot de passe invalide : « faible »
- valide, d'au moins **12 caractères** et contenant au moins **un caractère spécial** (ni lettre, ni chiffre) : « fort »
- autre mot de passe valide : « moyen »
