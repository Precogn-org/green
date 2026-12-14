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
