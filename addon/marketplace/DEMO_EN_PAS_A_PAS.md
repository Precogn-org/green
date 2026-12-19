# Green — démo anglaise (greendemo_en) : pas-à-pas

Modèle : comptademo_en (registre des démos, variante `en` de `comptademo`). Rien n'est créé par cette
session : chaque étape ci-dessous est à faire par un responsable, sur ordre.

## Prérequis
- Démo FR en place : `greendemo` (organisation fille de `green`, sans billet, lecture seule).
- Page EN du volet/démo en ligne : https://structory.ai/en/green/demo/ (200, vérifié le 13/12).

## Étapes
1. **Registre des démos** (`demo_orgs.json`, module `green`) : ajouter une variante
   `{ "langue": "en", "monnaie": "<à décider>", "orgId": "greendemo_en",
      "classeurAddon": "Green — Demo (EN)", "statut": "officielle" }`.
   Monnaie : USD (règle des démos anglaises, comme comptademo_en).
2. **Organisation** `greendemo_en` : créée côté serveur par C01, sur ordre de V00 (go). Fille de `green`,
   langue `en`, données fictives uniquement.
3. **Classeur** « Green — Demo (EN) » : copie du classeur de démo, libellés en anglais.
4. **Add-on** : aucun réglage manuel. Le volet lit la variante EN dans le registre central
   (`GET /api/demo/orgs`) ; un compte anglais reçoit `greendemo_en` dès qu'elle est officielle.
5. **Test** : `node --test addon/tests/panneau.test.cjs` ; puis test réel d'un compte en anglais :
   volet, Communicator avec `lang=en`, démo `greendemo_en`, 0 erreur.
6. **Preuve** : URL du Communicator en 200 avec `orgId=greendemo_en&lang=en`, capture jointe à la PR.

## Ce qui n'est pas fait ici
- Aucune création d'organisation, aucune modification du registre, aucune modification du classeur.
