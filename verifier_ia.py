"""Vérifie que le modèle d'IA configuré dans .env répond correctement.

Utilisation :  python verifier_ia.py
"""
import json
import sys
import time

from veritwin.llm import ErreurIA, IA, extraire_json


def main():
    try:
        ia = IA()
    except ErreurIA as e:
        print(f"[ERREUR] Configuration : {e}")
        sys.exit(1)

    deja_testes = set()
    for role, f in ia.par_role.items():
        print(f"{role:8} -> {f.description()}")
        if f.est_demo:
            print("           mode démo : aucune IA réelle n'est appelée\n")
            continue
        if f.description() in deja_testes:
            print("           (déjà vérifié)\n")
            continue
        deja_testes.add(f.description())
        t = time.time()
        try:
            texte = f.generer("Tu réponds en JSON.", 'Calcule 100 * 0.9 et réponds {"resultat": <nombre>}.', json_mode=True)
            rep = extraire_json(texte)
            print(f"           [OK] réponse en {time.time() - t:.1f} s : {json.dumps(rep, ensure_ascii=False)}\n")
        except (ErreurIA, json.JSONDecodeError, ValueError) as e:
            print(f"           [ERREUR] {e}\n")
            sys.exit(1)


if __name__ == "__main__":
    main()
