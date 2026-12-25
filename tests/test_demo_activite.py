"""Le résultat de démo servi au site suit toujours la fonction."""

import json

from structory_green.demo_activite import DEMO_PATH, generer


def test_fichier_de_demo_egal_a_la_fonction():
    servi = json.loads(DEMO_PATH.read_text(encoding="utf-8"))
    assert servi == json.loads(json.dumps(generer(), ensure_ascii=False))


def test_total_central_dans_la_fourchette():
    total = generer()["totaux_kgco2e"]
    assert total["bas_kgco2e"] < total["central_kgco2e"] < total["haut_kgco2e"]
