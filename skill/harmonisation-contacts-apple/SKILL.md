---
name: harmonisation-contacts-apple
description: Nettoyer et harmoniser en sécurité les contacts Apple/iCloud depuis un Mac (casse des noms, numéros au format international, organisations, libellés), avec sauvegarde, test sur une fiche, journal réversible et vérification sur iCloud.com. À utiliser dès que l'utilisateur veut faire du ménage, corriger en masse ou uniformiser ses contacts sur Mac, iPhone ou iCloud, ou quand des contacts modifiés sur le Mac n'arrivent pas sur iCloud.com ou l'iPhone (erreurs CardDAV 403, 134092). Clean up, bulk-edit or troubleshoot syncing of Apple/iCloud Contacts on macOS.
---

# Harmoniser des contacts Apple

Corriger des fiches existantes sans jamais en créer, supprimer ni fusionner. macOS uniquement, avec les outils de ligne de commande Xcode (`xcode-select --install`).

## Principes

- **Les données restent sur le Mac.** Un carnet contient les coordonnées de tiers. Les scripts n'affichent que des comptages : lire leurs sorties, jamais `carnet.json`, les `.vcf`, les journaux ni `apercu.html`. Pour montrer une fiche, ouvrir la page locale avec `open` et désigner les fiches par leur numéro.
- **L'utilisateur valide les changements** dans l'aperçu avant toute écriture. Les règles automatiques se trompent sur certains noms.
- **« Enregistré sur le Mac » ne veut pas dire « arrivé sur iCloud ».** Ne pas annoncer la fin avant d'avoir comparé un export d'iCloud.com (étape 6).
- **S'arrêter au premier résultat inattendu**, chercher la cause en lecture seule, puis reprendre. Les scripts s'arrêtent d'eux-mêmes et reprennent sans refaire ce qui est fait.
- Ne jamais écrire dans les bases SQLite de Contacts, ni importer un VCF en masse : cela crée des doublons et perd des identifiants.

## Préparation

Choisir un dossier de travail durable, hors d'un dépôt Git et d'un dossier synchronisé. Dans la suite, `S` est le dossier `scripts` de cette compétence et `W` le dossier de travail.

```bash
W="$HOME/Library/Application Support/Harmonisation Contacts/$(date +%F)"; mkdir -p -m 700 "$W"
```

Conseiller aussi à l'utilisateur une archive complète : Contacts > Fichier > Exporter > Archive Contacts. C'est la seule sauvegarde qui contient les notes.

Dans un environnement isolé (Codex par exemple), `open`, `osascript` et `log` demandent une exécution hors bac à sable : la demander à l'utilisateur.

## Étapes

### 1. Compiler et autoriser

```bash
zsh "$S/build.sh" "$W"
```

Prévenir l'utilisateur qu'une fenêtre macOS va demander l'accès aux contacts. Une application séparée est nécessaire, car un terminal ou un agent sans le droit requis est refusé sans qu'aucune fenêtre ne s'affiche. Ne plus la recompiler ensuite : cela peut annuler l'autorisation.

### 2. Sauvegarder

```bash
APP="$W/Harmonisation Contacts.app"
open -n -W "$APP" --args dump "$W/avant" "$W/res.json"; cat "$W/res.json"
```

### 3. Proposer

Écrire `"$W/regles.json"` avec l'utilisateur :

```json
{
  "carnet": "iCloud",
  "pays": "FR",
  "noms": true, "prenoms": true, "telephones": true,
  "organisations": {"Ancien nom exact": "Nouveau nom"},
  "libelles": {"portable": "_$!<Mobile>!$_", "bureau": "_$!<Work>!$_"},
  "exclure": []
}
```

`pays` : FR, CH ou BE. Les numéros d'outre-mer, spéciaux ou incomplets sont laissés tels quels et listés à part.

```bash
python3 "$S/plan.py" "$W/avant/carnet.json" "$W/regles.json" "$W" && open "$W/apercu.html"
```

Demander les numéros de fiches à exclure, les ajouter à `exclure`, relancer, puis obtenir un accord explicite.

### 4. Tester, puis appliquer

Le nombre est la limite de fiches à modifier : `1` pour le test.

```bash
open -n -W "$APP" --args apply "$W/plan.json" "$W/avant/carnet.json" "$W/journal.jsonl" 1 "$W/res.json"; cat "$W/res.json"
```

Si `ok` est vrai, relancer la même commande avec `99999`. Les fiches avec note sont refusées par macOS sans effet (erreur 134092) et rangées dans `plan.json.notes.json`.

Pour celles-là, piloter l'app Contacts, après accord de l'utilisateur ; macOS demandera une autorisation d'automatisation :

```bash
python3 "$S/lots.py" appliquer "$W/plan.json.notes.json" "$W/journal.jsonl" --limite 1
python3 "$S/lots.py" appliquer "$W/plan.json.notes.json" "$W/journal.jsonl"
```

Garder les lots de 6 et les pauses : des modifications trop rapprochées ne partent jamais vers iCloud, sans aucun message d'erreur. Compter environ 20 secondes par lot et lancer les longues séries en arrière-plan.

### 5. Vérifier le Mac

```bash
open -n -W "$APP" --args dump "$W/apres" "$W/res.json"
python3 "$S/verifier.py" "$W/avant/carnet.json" "$W/apres/carnet.json" "$W/plan.json"
```

### 6. Vérifier iCloud

Demander à l'utilisateur d'exporter ses contacts depuis iCloud.com (Contacts > tout sélectionner > Exporter la vCard), puis :

```bash
python3 "$S/comparer_export.py" "$W/avant/carnet.json" "$W/plan.json" "<export.vcf>" "$W/en-retard.json"
```

S'il reste des fiches en retard, les relancer. Le script ajoute puis retire aussitôt une espace au nom, ce qui renvoie la fiche entière sans toucher aux notes :

```bash
python3 "$S/lots.py" retoucher "$W/en-retard.json" "$W/journal.jsonl" --limite 1
python3 "$S/lots.py" retoucher "$W/en-retard.json" "$W/journal.jsonl" --debut 1
```

Puis refaire l'export et la comparaison. Pour les quelques fiches encore refusées (403), l'utilisateur les corrige à la main sur iCloud.com.

### 7. Clore

Donner un bilan chiffré, ce qui n'a pas pu être vérifié (les notes notamment), et rappeler de : retirer l'accès aux contacts dans Réglages Système > Confidentialité et sécurité, supprimer les exports de Téléchargements, garder `W` quelques semaines.

En cas de problème, lire `references/depannage.md`.
