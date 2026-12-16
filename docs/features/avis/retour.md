# Retour d'experience : feature "avis" (notation de l'objet par l'emprunteur)

## Ce qui a bien fonctionne

- Le decoupage fiche -> plan -> implementation par petites etapes a tenu ses
  promesses : chaque etape du plan correspond a un commit isole, testable seul, et
  l'application reste dans un etat qui marche a chaque commit.
- Faire relire par un agent en contexte neuf a trouve un vrai defaut, pas du bruit
  cosmetique : un test qui ne verifiait que `GET /items/{id}` alors que le plan avait
  decide que la reputation devait aussi apparaitre dans `GET /items` (liste) - un vrai
  trou de couverture, non detecte par l'agent qui avait ecrit le code lui-meme.
- Le mutation testing a confirme que le correctif de la revue attrapait vraiment la
  regression (pas juste "le test passe maintenant") : code casse deliberement, test
  rouge observe, puis restaure.

## Ce qui s'est revele faux ou incomplet

- Le plan n'avait pas anticipe que changer la signature du constructeur de
  `ItemService` (pour lui ajouter `AvisRepository`) casserait un test
  (`test_authorization.py`) qui instanciait le service directement sans passer par
  `deps.py`. Le plan avait sous-estime la portee reelle d'un changement de signature
  de constructeur a travers la base de tests existante.
- Limitation d'outillage : les agents personnalises definis dans `.claude/agents/*.md`
  (`planificateur`, `relecteur`) ne sont pas reconnus comme type d'agent invocable
  directement dans cet environnement Claude Code - il a fallu les simuler via un agent
  generique a qui on colle les instructions completes en prompt. Fonctionnellement
  equivalent, mais pas l'usage "natif" prevu par le TP.
