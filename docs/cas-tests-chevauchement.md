# Cas de test du chevauchement de reservations

Decision : deux reservations jointives (l'une finit le jour ou l'autre commence) ne sont
**pas** en conflit. La requete de detection utilise des comparaisons strictes
(`date_debut < fin` et `date_fin > debut`), pas `<=`/`>=`.

Reservation existante de reference sur l'item 1 : du **2026-12-10** au **2026-12-15**, active.

| # | Cas | Creneau demande | Code attendu | Code obtenu |
|---|---|---|---|---|
| 1 | Avant, aucun chevauchement | 2026-12-01 au 2026-12-05 | 201 | 201 |
| 2 | Apres, aucun chevauchement | 2026-12-20 au 2026-12-25 | 201 | 201 |
| 3 | Chevauchement partiel au debut | 2026-12-08 au 2026-12-12 | 409 | 409 |
| 4 | Chevauchement partiel a la fin | 2026-12-13 au 2026-12-18 | 409 | 409 |
| 5 | Englobant (contient entierement l'existante) | 2026-12-05 au 2026-12-20 | 409 | 409 |
| 6 | Jointif (commence exactement quand l'existante finit) | 2026-12-15 au 2026-12-18 | 201 | 201 |

Autres regles metier verifiees :

| Cas | Code attendu | Code obtenu |
|---|---|---|
| `item_id` inexistant | 404 | 404 |
| Item existant mais `disponible=false` | 409 | 409 |
| `date_fin <= date_debut` | 422 | 422 |
| Annulation d'une reservation active | 200 | 200 |
| Annulation d'une reservation deja annulee | 409 | 409 |
| Annulation d'une reservation inexistante | 404 | 404 |
| Lecture d'une reservation inexistante | 404 | 404 |

Tous les cas ont ete rejoues depuis `curl` contre l'API reelle (voir egalement
`docs/review-couches.md` pour la grille de review de cette verticale).
