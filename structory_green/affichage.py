"""Résultat prêt à afficher (FR ou EN), calculé à partir du même modèle que le rapport.

Fonction pure : aucun réseau, aucun fichier, aucune donnée gardée. Elle sert de la même façon
quel que soit l'endroit où le calcul tourne (serveur ou téléphone) : c'est le choix de
confidentialité, qui appartient au fondateur, qui décide de l'endroit, pas ce module.
"""

from __future__ import annotations

from typing import Any

from . import __version__
from .factors import FactorSet
from .report import build_report

LANGUES = ("fr", "en")

TEXTES = {
    "fr": {
        "titre": "CO2e évité par an",
        "unite": "kg CO2e par an",
        "bas": "bas", "central": "central", "haut": "haut",
        "nature": "Modélisé à partir d'hypothèses et de facteurs publics ; ordre de grandeur, non vérifié par un tiers.",
        "periode": "Chiffres « par an » : estimation sur 12 mois.",
        "fictif": "Données fictives de démonstration.",
    },
    "en": {
        "titre": "CO2e avoided per year",
        "unite": "kg CO2e per year",
        "bas": "low", "central": "central", "haut": "high",
        "nature": "Modelled from assumptions and public factors; an order of magnitude, not checked by a third party.",
        "periode": "Per-year figures: estimate over 12 months.",
        "fictif": "Fictitious demonstration data.",
    },
}


def _arrondi(x: float) -> float:
    """Trois chiffres significatifs : on n'affiche pas une précision que le modèle n'a pas."""
    if x == 0:
        return 0.0
    return float(f"{x:.3g}")


def resultat_affichage(profile: dict[str, Any], factors: FactorSet, lang: str = "fr") -> dict[str, Any]:
    if lang not in LANGUES:
        raise ValueError(f"langue non prise en charge : {lang!r} (attendu : fr ou en)")
    t = TEXTES[lang]
    rep = build_report(profile, factors)
    f = rep["fourchette_evite_kgco2e"]
    fourchette = {s: _arrondi(f[s]) for s in ("bas", "central", "haut")}
    if not (fourchette["bas"] <= fourchette["central"] <= fourchette["haut"]):
        raise ValueError("fourchette incohérente : bas > central ou central > haut")
    sortie: dict[str, Any] = {
        "langue": lang,
        "organisation": rep["organisation"],
        "titre": t["titre"],
        "unite": t["unite"],
        "fourchette": fourchette,
        "libelles": {"bas": t["bas"], "central": t["central"], "haut": t["haut"]},
        "nature": t["nature"],
        "version_outil": __version__,
        "version_facteurs": rep["version_facteurs"],
    }
    if "periode" in rep:
        sortie["periode"] = t["periode"]
    if "fictive" in str(profile.get("organisation", "")).lower():
        sortie["avertissement"] = t["fictif"]
    return sortie
