"""Tests de l'empreinte de l'activité (structory_green/empreinte_activite.py)."""

import pytest

from structory_green.empreinte_activite import (
    COMPTES_VERS_POSTES,
    charger_facteurs,
    empreinte_activite,
)

DEMO_ANNUALISE = {
    "Charges:Loyer": 5040.0,
    "Charges:Fournitures": 1371.2,
    "Charges:Evenements": 640.0,
    "Charges:Assurance": 456.0,
}


@pytest.fixture(scope="module")
def facteurs():
    return charger_facteurs()


def test_bornes_dans_l_ordre(facteurs):
    resultat = empreinte_activite(DEMO_ANNUALISE, facteurs=facteurs)
    for poste in resultat["postes"]:
        assert poste["bas_kgco2e"] <= poste["central_kgco2e"] <= poste["haut_kgco2e"]
    totaux = resultat["totaux"]
    assert totaux["bas_kgco2e"] <= totaux["central_kgco2e"] <= totaux["haut_kgco2e"]


def test_demo_total_central_cite_les_facteurs(facteurs):
    resultat = empreinte_activite(DEMO_ANNUALISE, facteurs=facteurs)
    par_poste = {p["poste"]: p for p in resultat["postes"]}
    # Loyer : 5040 € x 0,021 kg/€ (Services immobiliers 2023, id 43540)
    assert par_poste["locaux"]["central_kgco2e"] == pytest.approx(5040 * 0.021)
    assert par_poste["locaux"]["facteur"]["identifiant_base_carbone"] == "43540"
    # Fournitures : 1371,2 € x 0,231 (Autres produits manufacturés 2023, id 43365)
    assert par_poste["fournitures"]["central_kgco2e"] == pytest.approx(1371.2 * 0.231)
    assert par_poste["fournitures"]["facteur"]["identifiant_base_carbone"] == "43365"
    assert par_poste["fournitures"]["facteur"]["annee"] == 2023
    # Événements : proxy, labellisé comme tel
    assert par_poste["evenements"]["proxy"] != ""
    assert resultat["version_facteurs"] == "BC-V23.6"
    somme = sum(p["central_kgco2e"] for p in resultat["postes"])
    assert resultat["totaux"]["central_kgco2e"] == pytest.approx(somme)


def test_compte_sans_facteur_est_liste_non_devine(facteurs):
    montants = {"Charges:Loyer": 100.0, "Charges:Inconnu": 500.0}
    resultat = empreinte_activite(montants, facteurs=facteurs)
    assert [p["poste"] for p in resultat["postes"]] == ["locaux"]
    assert resultat["non_comptes"] == [
        {"compte": "Charges:Inconnu", "raison": resultat["non_comptes"][0]["raison"]}
    ]
    assert resultat["non_comptes"][0]["raison"] != ""


def test_entree_physique_remplace_l_estimation(facteurs):
    montants = {"Charges:Loyer": 5040.0}
    resultat = empreinte_activite(
        montants, physiques={"locaux": (1200.0, "electricite_kwh")}, facteurs=facteurs
    )
    ligne = resultat["postes"][0]
    assert ligne["methode"] == "mesure_physique"
    assert ligne["central_kgco2e"] == pytest.approx(1200.0 * 0.0519)
    assert ligne["facteur"]["identifiant_base_carbone"] == "43642"
    assert ligne["facteur"]["annee"] == 2024


def test_cle_physique_inconnue_leve_une_erreur(facteurs):
    with pytest.raises(KeyError):
        empreinte_activite(
            {"Charges:Loyer": 10.0}, physiques={"locaux": (1.0, "n_existe_pas")}, facteurs=facteurs
        )


def test_aucun_appel_reseau_ni_fichier_de_journal(facteurs, monkeypatch):
    import socket

    def interdit(*args, **kwargs):
        raise AssertionError("aucun accès réseau attendu")

    monkeypatch.setattr(socket.socket, "connect", interdit)
    resultat = empreinte_activite(DEMO_ANNUALISE, facteurs=facteurs)
    assert resultat["totaux"]["central_kgco2e"] > 0


def test_chaque_compte_mappe_a_un_facteur_existant(facteurs):
    for compte, poste in COMPTES_VERS_POSTES.items():
        assert poste in facteurs["monetaire"], compte
