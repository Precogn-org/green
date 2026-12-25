"""Résultat de la démo « empreinte de l'activité » (journal fictif, six mois doublés).

Le total affiché sur le site vient de ce fichier, généré par la fonction empreinte_activite.
Le test tests/test_demo_activite.py vérifie que le fichier suit toujours la fonction.
"""

from __future__ import annotations

import json
from pathlib import Path

from structory_green.empreinte_activite import empreinte_activite

DEMO_PATH = Path(__file__).resolve().parent.parent / "demo_greendemo" / "activite_resultat.json"

# Six mois de charges du journal fictif : montants annualisés par multiplication par 2.
JOURNAL_SIX_MOIS = {
    "Charges:Loyer": 2520.0,
    "Charges:Fournitures": 685.6,
    "Charges:Evenements": 320.0,
    "Charges:Assurance": 228.0,
}
FACTEUR_ANNUALISATION = 2


def generer() -> dict:
    annuel = {compte: montant * FACTEUR_ANNUALISATION for compte, montant in JOURNAL_SIX_MOIS.items()}
    resultat = empreinte_activite(annuel)
    return {
        "journal": "fictif, six mois annualisés (× 2)",
        "version_facteurs": resultat["version_facteurs"],
        "totaux_kgco2e": {k: round(v, 1) for k, v in resultat["totaux"].items()},
        "postes": [
            {
                "poste": p["poste"],
                "central_kgco2e": round(p["central_kgco2e"], 1),
                "identifiant_base_carbone": p["facteur"]["identifiant_base_carbone"],
                "annee": p["facteur"]["annee"],
                "proxy": bool(p["proxy"]),
            }
            for p in resultat["postes"]
        ],
        "non_comptes": resultat["non_comptes"],
    }


def ecrire(chemin: Path = DEMO_PATH) -> None:
    chemin.write_text(json.dumps(generer(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ecrire()
