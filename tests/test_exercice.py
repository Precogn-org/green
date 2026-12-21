"""Période de l'exercice (ticket Green #479) : bornes, libellé, validation."""

from datetime import date

import pytest

from structory_green.exercice import (bornes_exercice, libelle_exercice,
                                      valider_exercice_debut)
from structory_green.model import ProfileError


def test_defaut_annee_civile():
    assert bornes_exercice(None, date(2026, 12, 14)) == (date(2026, 1, 1), date(2027, 1, 1))
    assert libelle_exercice(None, date(2026, 12, 14)) == "exercice du 01/01/2026 au 31/12/2026"


def test_exercice_avril_avant_et_apres_la_date_de_debut():
    assert bornes_exercice("04-01", date(2026, 12, 14)) == (date(2026, 4, 1), date(2027, 4, 1))
    assert bornes_exercice("04-01", date(2026, 2, 10)) == (date(2025, 4, 1), date(2026, 4, 1))


def test_jour_de_debut_inclus_fin_exclusive():
    assert bornes_exercice("04-01", date(2026, 4, 1)) == (date(2026, 4, 1), date(2027, 4, 1))
    assert libelle_exercice("04-01", date(2026, 4, 1)) == "exercice du 01/04/2026 au 31/03/2027"


@pytest.mark.parametrize("valeur", ["13-01", "00-10", "4-1", "02-30", "02-29", "abc", 412])
def test_valeurs_invalides_refusees(valeur):
    with pytest.raises(ProfileError):
        valider_exercice_debut(valeur)


def test_absent_vaut_defaut():
    assert valider_exercice_debut(None) == "01-01"


# ------------------------------------------------ option « exercice » (ticket #532)
import copy
from pathlib import Path

import yaml

from structory_green.exercice import valider_periode
from structory_green.factors import load_factors
from structory_green.report import build_report, to_markdown

EXEMPLE = Path(__file__).resolve().parent.parent / "examples" / "org_exemple.yaml"


def _profil():
    with open(EXEMPLE, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def test_par_defaut_le_rapport_ne_change_pas():
    factors = load_factors()
    rep = build_report(_profil(), factors, date(2026, 12, 14))
    assert "periode" not in rep
    assert "Période des chiffres" not in to_markdown(rep)


def test_option_exercice_ajoute_la_periode():
    factors = load_factors()
    profil = copy.deepcopy(_profil())
    profil["periode"] = "exercice"
    profil["exercice_debut"] = "04-01"
    rep = build_report(profil, factors, date(2026, 12, 14))
    assert rep["periode"] == {"exercice_debut": "04-01", "libelle": "exercice du 01/04/2026 au 31/03/2027"}
    assert "Période des chiffres « par an » : exercice du 01/04/2026 au 31/03/2027" in to_markdown(rep)


def test_exercice_debut_seul_sans_option_est_ignore():
    factors = load_factors()
    profil = copy.deepcopy(_profil())
    profil["exercice_debut"] = "04-01"
    assert "periode" not in build_report(profil, factors, date(2026, 12, 14))


@pytest.mark.parametrize("valeur", ["oui", "calendaire_bis", 1])
def test_option_periode_invalide_refusee(valeur):
    with pytest.raises(ProfileError):
        valider_periode(valeur)


def test_option_calendaire_equivaut_au_defaut():
    assert valider_periode("calendaire") == "calendaire"
    assert valider_periode(None) is None
