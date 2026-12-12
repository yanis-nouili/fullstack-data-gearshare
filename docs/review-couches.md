# Review de la verticale reservations

Verticale ecrite en suivant exactement l'architecture de `items` (etape 4). Review faite a
froid juste apres l'ecriture, en relisant chaque fichier contre la grille du TP.

| Point de controle | OK / KO | Ce que j'ai corrige |
|---|---|---|
| Aucun SQL ni requête SQLAlchemy dans le router | OK | - |
| Aucune `HTTPException` dans le service (uniquement les exceptions métier) | OK | - |
| Aucun `commit()` dans le repository | OK | `add()` fait seulement `add` + `flush` + `refresh` |
| `response_model` sur les 4 routes | OK | - |
| Schéma de lecture construit depuis l'objet SQLAlchemy, sans champ interne | OK | `ReservationRead` via `from_attributes=True` ; le modele `Reservation` n'a pas de champ sensible a filtrer |
| La requête de chevauchement couvre les cinq cas, y compris l'englobant | OK | Verifie par les 6 cas de `docs/cas-tests-chevauchement.md`, y compris l'englobant (cas 5) |
| Pas de f-string dans une requête SQL | OK | `select()` SQLAlchemy partout, aucune requete texte |
| Pas de N+1 sur `GET /reservations` (si la relation `item` est chargée) | OK | Non applicable : `ReservationRead` n'expose pas de relation imbriquee (pas de champ `item`), donc pas de risque de N+1 a ce stade |
| Migration relue, `downgrade()` testé | OK | Non applicable : le modele `Reservation` n'a pas change depuis la migration initiale (etape 3), deja relue et testee a ce moment-la |
| Aucune dépendance ajoutée sans justification | OK | - |

## Experience de mutation sur la suite d'autorisation (seance 5, etape 6)

Retrait temporaire de `CurrentUser` de la route `DELETE /items/{id}` (remplace par un appel qui
contourne la verification de proprietaire). Resultat : **2 tests echouent**
(`test_anonyme_ne_peut_pas_supprimer_item`, `test_autre_ne_peut_pas_supprimer_item`), confirmant
que la suite protege bien cette route. Protection remise immediatement apres, suite repassee a
31 passed / 29 skipped.

Note sur la premiere ligne du bug trouve a l'ecriture (hors grille, car corrige avant toute
review) : `ReservationRepository.list()` doit etre declaree **apres**
`find_chevauchements()` dans la classe, car une methode nommee `list` masque le type
builtin `list[...]` pour toute annotation de retour ecrite plus loin dans le meme corps de
classe (`TypeError: 'function' object is not subscriptable` au chargement du module). Meme
piege absent de `ItemRepository` car aucune methode n'y utilise `list[...]` apres la
definition de `list()`.
