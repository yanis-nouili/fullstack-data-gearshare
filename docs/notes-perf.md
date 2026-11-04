# N+1 sur GET /items (etape 5)

`ItemRead` enrichi d'un champ `owner` (schema `OwnerRead`, limite a `id` et `display_name`,
jamais `email` ni `password_hash`). Pas de nouvelle route : `GET /items` renvoie desormais ce
champ pour chaque item.

## Jeu de donnees

3 utilisateurs (Alice, Bob, Chloe), 21 items repartis sur les 3 (7 chacun environ), via
`generate_series`. Avec un seul proprietaire pour tous les items, l'identity map de
SQLAlchemy aurait masque le probleme (un seul SELECT reutilise pour tous les items du meme
owner_id) : il faut plusieurs proprietaires distincts pour le voir reellement.

## Avant correction

`SQL_ECHO=true`, puis `GET /items?limit=50` : **4 requetes SELECT** au lieu d'une liste
paginee qui devrait en faire 2 au maximum (la liste, puis les proprietaires) : 1 pour
`items`, et 3 pour `users`, une par `owner_id` distinct rencontre (pas une par item, grace au
cache de session, mais le nombre croit avec le nombre de proprietaires differents, donc
potentiellement jusqu'a N si chaque item a un proprietaire different).

Origine : `ItemRepository.list()` renvoie des objets `Item` sans charger la relation `owner`.
Rien dans le code applicatif ne boucle explicitement ; c'est la serialisation de `ItemRead`
(l'acces a `item.owner.display_name` pour chaque item) qui declenche un lazy-load par
proprietaire distinct, un a la fois.

## Correction

`select(Item).options(selectinload(Item.owner))` dans `ItemRepository.list()` : SQLAlchemy
charge tous les proprietaires necessaires en une seule requete supplementaire
(`WHERE users.id IN (...)`), plutot qu'une requete par proprietaire distinct.

## Apres correction

**2 requetes SELECT**, quel que soit le nombre de proprietaires distincts dans la page : une
pour `items`, une pour `users` avec un `IN (...)` qui regroupe tous les identifiants
necessaires. Verifie avec les 3 proprietaires du jeu de test.

`SQL_ECHO` remis a `false` apres la mesure.
