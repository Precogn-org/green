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
   Monnaie : comptademo_en utilise USD ; à trancher pour Green (question ouverte).
2. **Organisation** `greendemo_en` : créée sur la plateforme comme fille de `green`, langue `en`,
   sur ordre du responsable. Données fictives uniquement.
3. **Classeur** « Green — Demo (EN) » : copie du classeur de démo, libellés en anglais.
4. **Add-on** : poser la propriété de script `DEMO_ORG_ID_EN = greendemo_en` (Paramètres du projet).
   Sans elle, un compte anglais voit la démo FR en Communicator anglais.
5. **Test** : `node --test addon/tests/panneau.test.cjs` ; puis test réel d'un compte en anglais :
   volet, Communicator avec `lang=en`, démo `greendemo_en`, 0 erreur.
6. **Preuve** : URL du Communicator en 200 avec `orgId=greendemo_en&lang=en`, capture jointe à la PR.

## Ce qui n'est pas fait ici
- Aucune création d'organisation, aucune modification du registre, aucune modification du classeur.
