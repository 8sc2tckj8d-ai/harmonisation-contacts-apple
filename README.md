# Harmonisation de contacts Apple

*[English summary](README.en.md)*

Faire le ménage dans ses contacts iCloud depuis un Mac : noms en majuscules, numéros sans indicatif, organisations écrites de trois façons. Avec sauvegarde, test sur une fiche, journal et vérification du résultat, sans envoyer son carnet à un service tiers.

> Ce projet pédagogique est fourni en l’état, sans engagement de maintenance ni d’assistance individuelle. Les discussions entre utilisateurs doivent rester exemptes de données personnelles. Créer une archive complète du carnet et tester sur une fiche fictive avant toute modification.

Utilisable **avec Claude ou Codex**, sous forme de compétence, ou **sans IA**, avec les scripts seuls.

## Pourquoi

Corriger quelques centaines de fiches semble simple. En pratique, quatre pièges sont apparus :

1. **macOS refuse parfois l'accès sans rien afficher.** Un terminal ou un agent n'a pas toujours le droit de demander l'accès aux contacts. Il faut une petite application.
2. **Les fiches avec note sont bloquées.** Apple réserve les notes aux applications autorisées ; l'enregistrement échoue avec l'erreur 134092. Il faut passer par l'app Contacts.
3. **Une correction visible sur le Mac peut ne jamais arriver sur iCloud.** Des modifications trop rapprochées se perdent, sans message d'erreur. Une part notable des fiches peut être concernée.
4. **Seul iCloud.com fait foi.** Il faut exporter les contacts depuis le site et comparer.

Ces outils contournent les trois premiers et automatisent la comparaison.

## Ce que ça fait, et ne fait pas

| Oui | Non |
|---|---|
| Casse des noms et prénoms | Fusion de doublons |
| Numéros au format international (FR, CH, BE) | Création ou suppression de fiches |
| Noms d'organisations, selon votre liste | Lecture ou modification des notes |
| Libellés personnalisés vers libellés Apple | Envoi de données sur Internet |

## L'astuce, sans aucun script

Si une fiche corrigée sur le Mac reste ancienne sur iCloud.com ou l'iPhone :

1. ouvrez-la dans Contacts sur le Mac, ajoutez une espace à la fin du nom et validez ;
2. attendez une minute, retirez l'espace et validez de nouveau ;
3. vérifiez la fiche sur iCloud.com.

Toute vraie modification renvoie la fiche **entière**, y compris les corrections restées bloquées. Pour un grand nombre de fiches, les scripts font la même chose par petits lots espacés. Si une fiche est toujours refusée, corrigez-la directement sur iCloud.com.

Ne désactivez pas Contacts dans les réglages iCloud du Mac pour « forcer » l'envoi : les modifications en attente pourraient être perdues.

## Installation

macOS avec les outils Xcode : `xcode-select --install`.

**Claude Code**
```bash
mkdir -p ~/.claude/skills && cp -R skill/harmonisation-contacts-apple ~/.claude/skills/
```

**Codex** (selon la version, le dossier est `~/.agents/skills` ou `~/.codex/skills`)
```bash
mkdir -p ~/.codex/skills && cp -R skill/harmonisation-contacts-apple ~/.codex/skills/
```

Puis demandez par exemple : « Harmonise mes contacts iCloud, en me montrant les changements avant de les appliquer. »

**Sans IA** : suivez les étapes de [SKILL.md](skill/harmonisation-contacts-apple/SKILL.md) ; chaque commande s'y trouve, avec `S` pour le dossier `scripts`.

## Confidentialité

Vos contacts sont aussi les données d'autres personnes. Les scripts ne font aucun appel réseau et n'affichent que des comptages ; la seule transmission est la synchronisation iCloud habituelle. Avec un assistant IA, cette protection dépend aussi de lui : la compétence lui demande de ne pas ouvrir les fichiers de données, mais ne peut pas l'en empêcher techniquement.

Ne publiez jamais votre dossier de travail : il contient votre carnet en clair.

## Limites

- Testé sur un seul Mac et un seul carnet. Les scripts publiés sont une version généralisée de ceux utilisés alors : **faites d'abord une archive complète** (Contacts > Fichier > Exporter > Archive Contacts) et commencez par une fiche.
- Les règles de casse se trompent sur certains noms (« McDonald », « de La Tour »). Relisez l'aperçu.
- Quelques fiches peuvent rester refusées par iCloud (erreur 403) ; corrigez-les sur le site.

## Tests

```bash
python3 -m unittest discover -s tests
```

Les tests n'utilisent que des contacts fictifs et ne touchent pas à votre carnet.

## Licence

[MIT](LICENSE). Apple, iCloud, Claude, Codex et ChatGPT sont des marques de leurs propriétaires respectifs ; ce projet n'est affilié à aucun d'eux.

## Contrôle automatisé

Depuis la racine du dépôt, lancer `python3 -m unittest discover -s tests`. Les tests utilisent des données fictives.

## Assistance par IA

OpenAI Codex et Claude Code ont contribué à la rédaction ou à la revue de ce projet. L’auteur reste responsable des choix techniques et de la publication.
