"""Processus enfant : charge un module et appelle la fonction testée sur chaque cas lu sur stdin.

Entrée (JSON) : {"fonction": "nom", "cas": [[arg1, arg2, ...], ...]}
Sortie (JSON) : {"resultats": [{"valeur": ...} ou {"exception": "NomErreur", "message": "..."}]}
"""
import importlib.util
import json
import math
import sys
from decimal import Decimal


def normaliser(v):
    """Transforme un résultat Python en valeur JSON comparable."""
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        return round(v, 9) if math.isfinite(v) else repr(v)   # NaN / infini : non représentables en JSON
    if isinstance(v, Decimal):
        return round(float(v), 9) if v.is_finite() else repr(v)
    if isinstance(v, (list, tuple)):
        return [normaliser(x) for x in v]
    if isinstance(v, dict):
        return {str(k): normaliser(x) for k, x in v.items()}
    if isinstance(v, (set, frozenset)):
        return sorted((normaliser(x) for x in v), key=repr)
    return repr(v)


def main():
    chemin = sys.argv[1]
    demande = json.loads(sys.stdin.read())
    try:
        spec = importlib.util.spec_from_file_location("module_teste", chemin)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        fonction = getattr(module, demande["fonction"])
    except Exception as e:  # noqa: BLE001 - on rapporte toute erreur de chargement
        print(json.dumps({"erreur_chargement": f"{type(e).__name__}: {e}"}))
        return
    resultats = []
    for args in demande["cas"]:
        try:
            resultats.append({"valeur": normaliser(fonction(*args))})
        except Exception as e:  # noqa: BLE001
            resultats.append({"exception": type(e).__name__, "message": str(e)[:120]})
    print(json.dumps({"resultats": resultats}, ensure_ascii=False))


if __name__ == "__main__":
    main()
