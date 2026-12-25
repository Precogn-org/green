"""Total proportionnel au volume (branche 479) : le calcul fixe sort du total ; volume nul = zéro évité."""
import copy
import sys
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from structory_green.factors import load_factors  # noqa: E402
from structory_green.model import compute_once  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
PROFIL = yaml.safe_load((RACINE / "demo_greendemo" / "profil_demo.yaml").read_text(encoding="utf-8"))
FACTEURS = load_factors(RACINE / "factors" / "factors.yaml")


def avec(**uf):
    p = copy.deepcopy(PROFIL)
    p["unite_fonctionnelle"].update(uf)
    return p


class TotalProportionnel(unittest.TestCase):
    def test_volume_nul_zero_evite(self):
        r = compute_once(avec(entries_per_month=0, attachments_gb=0, attachments_new_gb_per_year=0), FACTEURS, "central")
        self.assertAlmostEqual(r["evite_proportionnel_kgco2e"]["total"], 0.0, places=12)

    def test_proportionnel_plus_fixe_egale_total_v01(self):
        r = compute_once(PROFIL, FACTEURS, "central")
        somme = r["evite_proportionnel_kgco2e"]["total"] + r["fixe_kgco2e"]["calcul"]
        self.assertAlmostEqual(somme, r["evite_kgco2e"]["total"], places=9)

    def test_demo_total_v01_inchange(self):
        r = compute_once(PROFIL, FACTEURS, "central")
        self.assertAlmostEqual(r["evite_kgco2e"]["total"], 0.4894, places=3)   # valeur publiée de la démo

    def test_lineaire_en_flux_annuel(self):
        # Le réseau est un flux annuel (pas cumulé) : on double le flux annuel, pas l'historique.
        a = compute_once(avec(entries_per_month=23, attachments_gb=0, attachments_new_gb_per_year=0), FACTEURS, "central")
        b = compute_once(avec(entries_per_month=46, attachments_gb=0, attachments_new_gb_per_year=0), FACTEURS, "central")
        self.assertAlmostEqual(b["evite_proportionnel_kgco2e"]["total"], 2 * a["evite_proportionnel_kgco2e"]["total"], places=9)


if __name__ == "__main__":
    unittest.main()
