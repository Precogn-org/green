"""Période de l'exercice de l'organisation (règle « exercice » de PreCogn, ticket Green #479).

Même règle que navigator (_bornesCarte, 14/12/2026) : `exerciceDebut` au format « MM-JJ » ;
année civile (01-01) par défaut. La borne de fin est exclusive (début de l'exercice suivant).
"""

from __future__ import annotations

import re
from datetime import date

from .model import ProfileError

_MM_JJ = re.compile(r"^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$")
DEFAUT = "01-01"
PERIODES = (None, "calendaire", "exercice")   # « periode » du profil : défaut = aucun changement


def valider_exercice_debut(valeur: str | None) -> str:
    """Retourne « MM-JJ » valide ; « 01-01 » si absent ; ProfileError sinon."""
    if valeur is None:
        return DEFAUT
    if not isinstance(valeur, str) or not _MM_JJ.match(valeur):
        raise ProfileError(f"exercice_debut invalide : {valeur!r} (attendu « MM-JJ », ex. « 04-01 »)")
    if valeur == "02-29" or (valeur[:2] == "02" and int(valeur[3:]) > 28):
        raise ProfileError("exercice_debut invalide : février ne compte que 28 jours (utiliser 02-28)")
    return valeur


def bornes_exercice(exercice_debut: str | None = None, maintenant: date | None = None) -> tuple[date, date]:
    """(début, fin exclusive) de l'exercice en cours à la date donnée."""
    mm, jj = (int(x) for x in valider_exercice_debut(exercice_debut).split("-"))
    ajd = maintenant or date.today()
    debut = date(ajd.year, mm, jj)
    if debut > ajd:
        debut = date(ajd.year - 1, mm, jj)
    fin = date(debut.year + 1, mm, jj)
    return debut, fin


def libelle_exercice(exercice_debut: str | None = None, maintenant: date | None = None) -> str:
    """Libellé affiché avec les chiffres « par an » : « exercice du 01/04/2026 au 31/03/2027 »."""
    debut, fin = bornes_exercice(exercice_debut, maintenant)
    dernier = date.fromordinal(fin.toordinal() - 1)   # la borne de fin est exclusive
    return f"exercice du {debut:%d/%m/%Y} au {dernier:%d/%m/%Y}"


def valider_periode(valeur: str | None) -> str | None:
    """Option du profil : None/« calendaire » = comportement par défaut (aucune période affichée) ; « exercice » = option."""
    if valeur not in PERIODES:
        raise ProfileError(f"periode invalide : {valeur!r} (attendu « exercice » ou absent)")
    return valeur
