"""Processus enfant : charge un module et appelle calculer_prix sur chaque cas lu sur stdin."""
import importlib.util
import json
import sys


def main():
    chemin = sys.argv[1]
    cas = json.loads(sys.stdin.read())
    try:
        spec = importlib.util.spec_from_file_location("module_teste", chemin)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        fonction = module.calculer_prix
    except Exception as e:  # noqa: BLE001 - on rapporte toute erreur de chargement
        print(json.dumps({"erreur_chargement": f"{type(e).__name__}: {e}"}))
        return
    resultats = []
    for c in cas:
        try:
            v = fonction(c["total"], c["nb_articles"], c["vip"])
            resultats.append({"valeur": round(float(v), 6)})
        except Exception as e:  # noqa: BLE001
            resultats.append({"exception": type(e).__name__, "message": str(e)[:120]})
    print(json.dumps({"resultats": resultats}))


if __name__ == "__main__":
    main()
