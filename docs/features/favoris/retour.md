# Retour d'expérience : feature "favoris"

## Ce qui a bien fonctionné

- Première feature de ce projet entièrement nouvelle (table, modèle, repository, service,
  routes, frontend) construite sans aucun changement de signature sur un service existant :
  le plan a correctement anticipé que `FavoriService` pouvait se construire directement avec
  `ItemRepository`/`AvisRepository`, sans jamais dépendre d'`ItemService`. Conséquence directe :
  aucun test existant à toucher, comme pour "mes-reservations" avant elle.
- Le piège de masquage d'annotation `list[...]` (déjà rencontré pour les features précédentes)
  a été évité dès l'écriture, en choisissant `list_for_user` comme nom de méthode plutôt que
  `list` — le plan l'avait explicitement anticipé.
- La suppression en cascade (contrainte FK `ON DELETE CASCADE`, pas de relation ORM
  `cascade="all, delete-orphan"` sur `Item`/`User`) a été vérifiée par un vrai `DELETE` SQL
  direct, pas seulement en théorie : le favori disparaît bien quand l'objet est supprimé.

## Ce qui s'est révélé faux ou incomplet

- Le premier jet du test de tri (`test_list_for_user_trie_par_created_at_ascendant`) n'était
  **pas mutation-testable**, découvert seulement à la revue : PostgreSQL fige la valeur de
  `now()` pour toute la durée d'une transaction, et la fixture de test (`db`) n'ouvre qu'une
  seule transaction par test, jamais committée entre deux insertions. Les deux favoris du test
  obtenaient donc le même `created_at`, et l'ordre physique des lignes (= ordre d'insertion)
  faisait passer le test même sans le `.order_by(...)` dans le repository. Corrigé en fixant
  des timestamps explicites et distincts, avec l'id le plus petit portant volontairement le
  timestamp le plus tardif — pour que seul un vrai tri par date produise le bon résultat.
  Confirmé par mutation testing (retrait du tri → rouge → restauration).
- La fiche et le plan initiaux ne couvraient que la page de détail d'un objet et la page
  dédiée `/favoris`. L'utilisateur a demandé, pendant la recette, d'étendre le même bouton à
  la liste générale des objets (`/items`) pour voir et basculer ses favoris sans ouvrir chaque
  objet — un besoin réel mais pas anticipé par le cadrage initial. Le plan a été complété après
  coup (addendum) plutôt qu'avant l'implémentation, ce qui montre une limite de l'exercice de
  cadrage amont : certains besoins d'ergonomie n'émergent qu'en utilisant la fonctionnalité.
- Le style visuel du bouton a changé deux fois après la première implémentation (texte →
  bouton avec bordure → cœur seul sans chrome, "comme sur Vinted"), confirmant qu'un simple
  texte en entrée de fiche ("bouton Ajouter aux favoris/Retirer des favoris") ne suffit pas à
  cadrer un rendu visuel : ce genre de détail se tranche plus vite en le voyant dans le
  navigateur qu'en le décrivant à l'avance.

## Décision notée pour plus tard

Le relecteur a signalé que `list_items_page` appelle désormais le backend une fois de plus par
affichage de `/items` (pour calculer les favoris de l'utilisateur courant) — acceptable pour le
volume annoncé dans la fiche, mais à surveiller si la liste d'objets grossit significativement.
