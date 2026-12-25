"""Résultat affiché (FR/EN) : mêmes chiffres que le rapport, aucun réseau, données fictives du démo."""
import sys
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from structory_green.affichage import resultat_affichage  # noqa: E402
from structory_green.factors import load_factors  # noqa: E402
from structory_green.report import build_report  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
PROFIL = yaml.safe_load((RACINE / "demo_greendemo" / "profil_demo.yaml").read_text(encoding="utf-8"))
FACTEURS = load_factors(RACINE / "factors" / "factors.yaml")


class AffichageDemo(unittest.TestCase):
    def test_fourchette_ordonnee_et_meme_chiffre_que_le_rapport(self):
        fr = resultat_affichage(PROFIL, FACTEURS, "fr")
        rap = build_report(PROFIL, FACTEURS)["fourchette_evite_kgco2e"]
        self.assertLessEqual(fr["fourchette"]["bas"], fr["fourchette"]["central"])
        self.assertLessEqual(fr["fourchette"]["central"], fr["fourchette"]["haut"])
        self.assertAlmostEqual(fr["fourchette"]["central"], rap["central"], delta=abs(rap["central"]) * 0.01 + 1e-9)

    def test_francais_et_anglais_meme_chiffres(self):
        fr = resultat_affichage(PROFIL, FACTEURS, "fr")
        en = resultat_affichage(PROFIL, FACTEURS, "en")
        self.assertEqual(fr["fourchette"], en["fourchette"])
        self.assertEqual(fr["libelles"]["central"], "central")
        self.assertEqual(en["libelles"]["haut"], "high")
        self.assertIn("kg CO2e", en["unite"])
        self.assertNotEqual(fr["nature"], en["nature"])

    def test_donnees_fictives_signalees(self):
        self.assertIn("fictives", resultat_affichage(PROFIL, FACTEURS, "fr")["avertissement"])
        self.assertIn("Fictitious", resultat_affichage(PROFIL, FACTEURS, "en")["avertissement"])

    def test_langue_inconnue_refusee(self):
        with self.assertRaises(ValueError):
            resultat_affichage(PROFIL, FACTEURS, "de")

    def test_module_sans_reseau(self):
        source = (RACINE / "structory_green" / "affichage.py").read_text(encoding="utf-8")
        for interdit in ("import requests", "urllib", "socket", "http.client", "open("):
            self.assertNotIn(interdit, source)


if __name__ == "__main__":
    unittest.main()
