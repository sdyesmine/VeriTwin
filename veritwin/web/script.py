"""Transforme les actions de l'agent en un vrai fichier de tests automatisés (pytest + Playwright).

Le fichier généré peut être gardé dans le projet testé et relancé après chaque modification :
c'est un test de régression automatique.
"""
import json
import re
from datetime import datetime


def _nom_test(i, titre):
    base = re.sub(r"[^a-z0-9]+", "_", titre.lower().encode("ascii", "ignore").decode())[:50].strip("_")
    return f"test_{i:02d}_{base or 'scenario'}"


def generer(url, scenarios):
    """`scenarios` : [{"titre", "attendu", "actions": [enregistrements], "bugs": [...]}]."""
    lignes = [
        f'"""Tests générés automatiquement par VeriTwin pour {url}',
        f"le {datetime.now():%d/%m/%Y à %H:%M}.",
        "",
        "Lancer :  pytest " + "test_site_veritwin.py",
        '"""',
        "import pytest",
        "from playwright.sync_api import expect, sync_playwright",
        "",
        f"URL = {json.dumps(url)}",
        "",
        "",
        "@pytest.fixture",
        "def page():",
        "    with sync_playwright() as p:",
        '        navigateur = p.chromium.launch(channel="chrome")',
        "        page = navigateur.new_page()",
        "        page.goto(URL)",
        "        yield page",
        "        navigateur.close()",
    ]
    for i, sc in enumerate(scenarios, 1):
        lignes += ["", "", f"def {_nom_test(i, sc['titre'])}(page):",
                   f'    """{sc["titre"]}', f"", f"    Attendu : {sc.get('attendu', '')}", '    """']
        utiles = 0
        for a in sc.get("actions", []):
            sel = a.get("selecteur")
            if a["type"] == "goto":
                lignes.append(f"    page.goto({json.dumps(a['url'])})")
            elif a["type"] == "back":
                lignes.append("    page.go_back()")
            elif not sel:
                lignes.append(f"    # Action sans sélecteur stable : {a['type']} sur « {a.get('nom', '')} »")
                continue
            elif a["type"] == "fill":
                lignes.append(f"    page.fill({json.dumps(sel)}, {json.dumps(a['valeur'])})")
                lignes.append(f"    expect(page.locator({json.dumps(sel)})).to_have_value({json.dumps(a['valeur'])})")
            elif a["type"] == "select":
                lignes.append(f"    page.select_option({json.dumps(sel)}, label={json.dumps(a['valeur'])})")
            else:
                lignes.append(f"    page.click({json.dumps(sel)})")
            utiles += 1
        for b in sc.get("bugs", []):
            lignes.append(f"    # Bug constaté par VeriTwin : {b['titre']} (attendu : {b['attendu']} ; obtenu : {b['obtenu']})")
        if not utiles:
            lignes.append("    pass")
    return "\n".join(lignes) + "\n"
