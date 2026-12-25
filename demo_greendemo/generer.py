"""Génère le journal FICTIF de la démo Green (greendemo), FR et EN, 6 mois (juillet-décembre 2026).
Organisation fictive : « Association Exemple » (aucune donnée réelle). Format : journal Ledger CLI (texte).
Usage : python3 generer.py  -> écrit journal_fr.ledger, journal_en.ledger et profil_demo.yaml dans ce dossier.
"""
import random, pathlib, datetime as dt

HERE = pathlib.Path(__file__).resolve().parent
random.seed(20261223)  # reproductible : même journal à chaque génération

MOIS = [(2026, m) for m in range(7, 13)]

def dates_du_mois(annee, mois):
    d = dt.date(annee, mois, 1)
    while d.month == mois:
        yield d
        d = d + dt.timedelta(days=1)

def ecritures(lang):
    random.seed(20261223)  # même tirage pour FR et EN : mêmes écritures, traduites
    fr = lang == "fr"
    banque = "Actif:Banque:BanqueExemple:compte" if fr else "Assets:Bank:ExampleBank:current"
    cot = "Produits:Cotisations" if fr else "Income:Membership"
    dons = "Produits:Dons" if fr else "Income:Donations"
    loyer = "Charges:Loyer" if fr else "Expenses:Rent"
    four = "Charges:Fournitures" if fr else "Expenses:Supplies"
    assu = "Charges:Assurance" if fr else "Expenses:Insurance"
    ev = "Charges:Evenements" if fr else "Expenses:Events"
    mon = "EUR" if fr else "USD"
    taux = 1.0 if fr else 1.08
    out = []
    for annee, mois in MOIS:
        jours = list(dates_du_mois(annee, mois))
        # Loyer le 1er, assurance le 5, cotisations réparties, dons et petites dépenses au fil du mois
        d0 = jours[0]
        out.append(entree(d0, "Loyer du mois" if fr else "Monthly rent", loyer, banque, round(420 * taux, 2), mon, fr))
        out.append(entree(jours[4], "Assurance locaux" if fr else "Premises insurance", assu, banque, round(38 * taux, 2), mon, fr))
        for i in range(random.randint(10, 14)):
            j = random.choice(jours)
            montant = random.choice([20, 25, 30, 35, 40, 50])
            out.append(entree(j, ("Cotisation adhérent" if fr else "Member subscription") + f" {i+1:02d}", cot, banque, round(montant * taux, 2), mon, fr, recette=True))
        for i in range(random.randint(2, 4)):
            j = random.choice(jours)
            montant = random.choice([50, 80, 120, 200])
            out.append(entree(j, ("Don reçu" if fr else "Donation received") + f" {i+1:02d}", dons, banque, round(montant * taux, 2), mon, fr, recette=True))
        for i in range(random.randint(4, 7)):
            j = random.choice(jours)
            libelle = random.choice(["Fournitures de bureau", "Papier et impression", "Affranchissements"] if fr else ["Office supplies", "Paper and printing", "Postage"])
            out.append(entree(j, libelle, four, banque, round(random.choice([9.9, 14.5, 22.0, 35.0]) * taux, 2), mon, fr))
        if mois in (9, 12):
            j = random.choice(jours)
            out.append(entree(j, "Goûter de rentrée" if fr else "Back-to-school event", ev, banque, round(160 * taux, 2), mon, fr))
    return out

def entree(d, libelle, compte_charge_ou_produit, banque, montant, mon, fr, recette=False):
    """Une écriture à deux lignes (partie double). Recette : la banque est débitée, le produit crédité."""
    date = d.strftime("%Y/%m/%d")
    lignes = []
    if recette:
        lignes.append(f"    {banque}  {montant:.2f} {mon}")
        lignes.append(f"    {compte_charge_ou_produit}  -{montant:.2f} {mon}")
    else:
        lignes.append(f"    {compte_charge_ou_produit}  {montant:.2f} {mon}")
        lignes.append(f"    {banque}  -{montant:.2f} {mon}")
    return f"{date} * {libelle}\n" + "\n".join(lignes) + "\n"

def ecrire(lang, nom, entete):
    lignes = ecritures(lang)
    texte = entete + "\n" + "\n".join(lignes)
    (HERE / nom).write_text(texte, encoding="utf-8")
    return len(lignes), len(texte.encode("utf-8"))

if __name__ == "__main__":
    n_fr, o_fr = ecrire("fr", "journal_fr.ledger",
        "; Journal de démonstration Green — Association Exemple — données 100 % fictives (juillet à décembre 2026)")
    n_en, o_en = ecrire("en", "journal_en.ledger",
        "; Green demo journal — Example Association — 100% fictitious data (July to December 2026)")
    # Profil dérivé du journal (pour le calcul du module) : écritures par mois et octets par écriture mesurés
    par_mois = n_fr / 6
    octets = o_fr / n_fr
    # Profil complet = profil d'exemple du module, seule la partie « unite_fonctionnelle » est remplacée par les valeurs mesurées
    import yaml, copy
    ex = yaml.safe_load((HERE.parent / "examples" / "org_exemple.yaml").read_text(encoding="utf-8"))
    prof = copy.deepcopy(ex)
    prof["organisation"] = "Association Exemple (fictive, démo Green)"
    prof["unite_fonctionnelle"] = {"entries_per_month": round(par_mois), "bytes_per_entry": round(octets),
        "history_years": 0.5, "attachments_gb": 0, "attachments_new_gb_per_year": 0}
    prof["notes"] = ["Démo fictive : valeurs mesurées sur journal_fr.ledger (6 mois), reste du profil = profil d'exemple du module."]
    (HERE / "profil_demo.yaml").write_text(yaml.safe_dump(prof, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print("FR", n_fr, "écritures,", o_fr, "octets ; EN", n_en, "écritures,", o_en, "octets")
    print("profil : écritures/mois", round(par_mois, 1), "octets/écriture", round(octets))
