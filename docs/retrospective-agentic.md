# Retour d'experience : developpement agentique (seance 6 et bonus V2)

Ce document couvre les deux features construites avec le workflow agentique
(`AGENTS.md` + skill `fiche-feature` + agents `planificateur`/`relecteur`) :

- **avis** (seance 6, V1) : notation de l'objet par l'emprunteur, cloture de reservation.
- **notation-emprunteur** (bonus, V2) : notation de l'emprunteur par le proprietaire.

Objectif : un retour honnete sur ce qui a bien fonctionne et ce qui s'est revele faux
ou incomplet en cours de route, pas un recit ou tout se serait passe parfaitement.

## Ce qui a bien fonctionne

- **Le decoupage fiche -> plan -> implementation par petites etapes** a tenu ses
  promesses : chaque etape du plan correspond a un commit isole, testable seul, et
  l'application reste dans un etat qui marche a chaque commit. Ca a rendu la revue et
  le debug beaucoup plus faciles que si tout avait ete ecrit d'un bloc.
- **Faire relire par un agent en contexte neuf** a trouve un vrai defaut a chaque fois
  (pas du bruit cosmetique) :
  - V1 : un test qui ne verifiait que `GET /items/{id}` alors que le plan avait decide
    que la reputation devait aussi apparaitre dans `GET /items` (liste) - un vrai trou
    de couverture, pas detecte par l'agent qui avait ecrit le code lui-meme.
  - V2 : aucun test ne prouvait que les deux reputations (objet vs personne) restent
    isolees quand les DEUX roles existent reellement sur la meme reservation - c'etait
    exactement le risque identifie dans la fiche, et pourtant personne (y compris
    l'agent qui a ecrit le code) ne l'avait teste explicitement avant la revue.
- **Le mutation testing** a chaque fois confirme que le correctif de la revue attrapait
  vraiment la regression (pas juste "le test passe maintenant") : on a reellement
  casse le code, vu le test rouge, puis restaure.
- **Deduire le role cote serveur plutot que de le lire dans la requete** (V2) a ete
  simple a mettre en place et a elimine par construction tout risque qu'un utilisateur
  se fasse passer pour l'autre role - une decision prise des la fiche qui a simplifie
  tout le reste.

## Ce qui s'est revele faux ou incomplet

- **Le plan de la V1 n'avait pas anticipe** que changer la signature du constructeur de
  `ItemService` (pour lui ajouter `AvisRepository`) casserait un test
  (`test_authorization.py`) qui instanciait le service directement sans passer par
  `deps.py`. Meme chose en V2 avec `ReservationService` (3 fichiers de tests touches).
  Dans les deux cas, le plan avait sous-estime la portee reelle d'un changement de
  signature de constructeur a travers la base de tests.
- **Le plan de la V2 n'avait pas anticipe** que renommer `AvisRepository.get_by_reservation`
  en `get_by_reservation_and_role` (etape 1) casserait immediatement le seul appelant,
  `AvisService.creer()` (dont la logique complete n'arrivait qu'a l'etape 2). Il a
  fallu un patch minimal et transitoire (role="emprunteur" en dur) pour garder
  l'application fonctionnelle entre les deux etapes - le plan supposait a tort que les
  etapes seraient totalement independantes les unes des autres au niveau de la
  compilation/execution, alors qu'elles partagent le meme fichier appelant.
- **Un test de la V1 encodait une regle devenue fausse par design en V2** :
  `test_ac_02_3_avis_refuse_si_pas_emprunteur` verifiait que le proprietaire ne pouvait
  pas noter - exactement le comportement que la V2 vient activer volontairement. Ce
  n'est pas une erreur de l'agent a proprement parler, mais ca montre qu'une feature
  qui etend volontairement une regle precedente oblige a revisiter les tests qui
  encodaient l'ancienne regle, pas seulement a en ajouter de nouveaux.
- **Limitation d'outillage** : les agents personnalises definis dans
  `.claude/agents/*.md` (`planificateur`, `relecteur`) ne sont pas reconnus comme type
  d'agent invocable directement dans cet environnement Claude Code - il a fallu les
  simuler via un agent generique a qui on colle les instructions completes en prompt.
  Fonctionnellement equivalent, mais ce n'est pas l'usage "natif" prevu par le TP.

## Decision explicitement laissee de cote

Le plan V2 a souleve un cas limite (auto-reservation : un utilisateur qui reserve son
propre objet) non traite par la fiche. Decision prise avec l'utilisateur : l'ignorer
pour l'instant et le documenter comme limitation connue plutot que de l'empecher - une
vraie feature separee serait necessaire pour corriger ca proprement.
