# Dépannage

| Symptôme | Cause constatée | Que faire |
|---|---|---|
| Accès refusé sans fenêtre (statut 2) | Le programme appelant n'a pas le droit `personal-information.addressbook` | Utiliser l'application de `build.sh`. Si elle est refusée, l'activer dans Réglages Système > Confidentialité et sécurité > Contacts |
| `ecriture refusee code 134092` | La fiche a une note ; Apple réserve les notes aux applications autorisées | Prévu : passer par `lots.py appliquer` |
| « № de téléphone » apparaît comme libellé | L'app Contacts l'ajoute quand on change un numéro sans libellé | Sans conséquence, signalé par `verifier.py` |
| Corrigé sur le Mac, ancien sur iCloud.com et l'iPhone | Modifications faites pendant un envoi en cours, jamais transmises | `comparer_export.py`, puis `lots.py retoucher` |
| Erreur 403 répétée pour les mêmes fiches | Refus du serveur, cause inconnue ; peut exister avant toute intervention | Corriger ces fiches sur iCloud.com, puis les modifier depuis l'iPhone ou le web |
| `fiche modifiee depuis la sauvegarde` | Quelqu'un a changé la fiche entre-temps | Refaire les étapes 2 à 4 |
| Identifiants internes différents après synchronisation | iCloud régénère ceux de certains champs | Sans conséquence si le contenu est identique |

## À ne pas faire

- Désactiver Contacts dans les réglages iCloud du Mac, ou se déconnecter, tant que des fiches sont en attente : elles pourraient être perdues.
- Ajouter un signe dans les notes pour forcer l'envoi : il resterait visible partout.

## Observer la synchronisation sans voir de données

`log` masque les données privées. Les lignes `copyLocalETagsForURLs:(N items)` correspondent aux fiches confirmées, `Code=403` aux refus.

```bash
/usr/bin/log show --last 10m --style compact --predicate 'process == "AddressBookSourceSync" AND subsystem == "com.apple.contacts.carddav"' | grep -oE 'SYNCBULKCHANGETASK|copyLocalETagsForURLs:\([0-9]+ items\)|Code=[0-9]+' | sort | uniq -c
```

Ces messages internes peuvent changer d'une version de macOS à l'autre : seul l'export d'iCloud.com fait foi.

## Revenir en arrière

`journal.jsonl` contient l'état avant chaque modification, et `avant/` le carnet complet (sans les notes). Pour annuler, créer un plan inversé (échanger `before` et `after`), refaire une sauvegarde qui servira de base, et l'appliquer avec la même procédure. Ne pas réimporter l'archive complète par-dessus iCloud sans raison grave : elle remplace tout le carnet.
