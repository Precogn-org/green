"""Empreinte de l'activité : montants du journal par poste -> kg CO2e (bas, central, haut).

Fonction pure : aucune lecture de journal, aucune écriture. Les facteurs viennent de
factors/base_carbone_activite.yaml (Base Carbone V23.6, ADEME). Un poste sans facteur
n'est jamais deviné : il est listé dans `non_comptes` avec sa raison.

Une entrée physique (kWh, litres, km) remplace l'estimation monétaire du poste concerné :
la même fonction produit alors le résultat, sans écran de saisie.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import yaml

DEFAULT_ACTIVITE_PATH = (
    Path(__file__).resolve().parent.parent / "factors" / "base_carbone_activite.yaml"
)

# Poste du journal (compte) -> poste de l'empreinte. Un compte absent d'ici est « non compté ».
COMPTES_VERS_POSTES: dict[str, str] = {
    "Charges:Loyer": "locaux",
    "Charges:Fournitures": "fournitures",
    "Charges:Evenements": "evenements",
    "Charges:Assurance": "assurance",
}

POSTES_NON_COMPTES_RAISON = "Aucun facteur sourcé pour ce compte : non compté, rien n'est estimé."


@dataclass(frozen=True)
class FacteurActivite:
    cle: str
    identifiant: str
    nom: str
    valeur: float
    unite: str
    incertitude_pct: float
    annee: int
    proxy: str
    kg_par_euro: float | None


def charger_facteurs(chemin: Path | str = DEFAULT_ACTIVITE_PATH) -> dict[str, Any]:
    """Lit le fichier de facteurs d'activité et renvoie son contenu brut."""
    with open(chemin, encoding="utf-8") as fichier:
        return yaml.safe_load(fichier)


def _facteur_monetaire(donnees: Mapping[str, Any], poste: str) -> FacteurActivite | None:
    entree = donnees["monetaire"].get(poste)
    if entree is None:
        return None
    return FacteurActivite(
        cle=poste,
        identifiant=str(entree["id"]),
        nom=entree["nom"],
        valeur=float(entree["valeur"]),
        unite=entree["unite"],
        incertitude_pct=float(entree["incertitude_pct"]),
        annee=int(entree["annee"]),
        proxy=entree.get("proxy", ""),
        kg_par_euro=float(entree["kg_par_euro"]),
    )


def _facteur_physique(donnees: Mapping[str, Any], cle: str) -> FacteurActivite | None:
    entree = donnees["physique"].get(cle)
    if entree is None:
        return None
    return FacteurActivite(
        cle=cle,
        identifiant=str(entree["id"]),
        nom=entree["nom"],
        valeur=float(entree["valeur"]),
        unite=entree["unite"],
        incertitude_pct=float(entree["incertitude_pct"]),
        annee=int(entree["annee"]),
        proxy="",
        kg_par_euro=None,
    )


def _bornes(valeur_kg: float, incertitude_pct: float) -> tuple[float, float]:
    """Bornes bas et haut : incertitude ADEME appliquée symétriquement (hypothèse de travail)."""
    marge = incertitude_pct / 100.0
    return valeur_kg * (1.0 - marge), valeur_kg * (1.0 + marge)


def _ligne_poste(
    poste: str,
    montant_eur: float | None,
    facteur: FacteurActivite,
    quantite: float | None,
) -> dict[str, Any]:
    if quantite is None:
        valeur_centrale = montant_eur * facteur.kg_par_euro
        methode = "montant_monetaire"
        quantite_utilisee = montant_eur
        unite_quantite = "€"
    else:
        valeur_centrale = quantite * facteur.valeur
        methode = "mesure_physique"
        quantite_utilisee = quantite
        unite_quantite = facteur.unite.split("/")[-1]
    bas, haut = _bornes(valeur_centrale, facteur.incertitude_pct)
    return {
        "poste": poste,
        "methode": methode,
        "quantite": quantite_utilisee,
        "unite_quantite": unite_quantite,
        "bas_kgco2e": bas,
        "central_kgco2e": valeur_centrale,
        "haut_kgco2e": haut,
        "facteur": {
            "cle": facteur.cle,
            "identifiant_base_carbone": facteur.identifiant,
            "nom": facteur.nom,
            "valeur": facteur.valeur,
            "unite": facteur.unite,
            "annee": facteur.annee,
            "incertitude_pct": facteur.incertitude_pct,
        },
        "proxy": facteur.proxy,
    }


def empreinte_activite(
    montants_par_compte: Mapping[str, float],
    physiques: Mapping[str, tuple[float, str]] | None = None,
    facteurs: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Calcule l'empreinte de l'activité.

    montants_par_compte : compte du journal (ex. « Charges:Loyer ») -> montant en euros,
        sur la période voulue (l'appelant annualise s'il le souhaite).
    physiques : poste -> (quantité, clé de facteur physique). Ex. {"locaux": (1200, "electricite_kwh")}.
        La quantité remplace l'estimation monétaire de ce poste.
    facteurs : contenu de factors/base_carbone_activite.yaml (chargé par défaut).

    Renvoie postes (avec facteur cité), non_comptes (avec raison) et totaux bas/central/haut en kg.
    """
    donnees = facteurs if facteurs is not None else charger_facteurs()
    physiques = dict(physiques or {})

    montants_par_poste: dict[str, float] = {}
    non_comptes: list[dict[str, Any]] = []
    for compte, montant in montants_par_compte.items():
        poste = COMPTES_VERS_POSTES.get(compte)
        if poste is None or _facteur_monetaire(donnees, poste) is None:
            non_comptes.append({"compte": compte, "raison": POSTES_NON_COMPTES_RAISON})
            continue
        montants_par_poste[poste] = montants_par_poste.get(poste, 0.0) + float(montant)

    postes: list[dict[str, Any]] = []
    for poste, montant in montants_par_poste.items():
        if poste in physiques:
            quantite, cle_physique = physiques[poste]
            facteur = _facteur_physique(donnees, cle_physique)
            if facteur is None:
                raise KeyError(f"Facteur physique inconnu : {cle_physique}")
            postes.append(_ligne_poste(poste, montant, facteur, float(quantite)))
        else:
            facteur = _facteur_monetaire(donnees, poste)
            postes.append(_ligne_poste(poste, montant, facteur, None))

    totaux = {
        "bas_kgco2e": sum(p["bas_kgco2e"] for p in postes),
        "central_kgco2e": sum(p["central_kgco2e"] for p in postes),
        "haut_kgco2e": sum(p["haut_kgco2e"] for p in postes),
    }
    return {
        "version_facteurs": donnees["version"],
        "postes": postes,
        "non_comptes": non_comptes,
        "totaux": totaux,
    }
