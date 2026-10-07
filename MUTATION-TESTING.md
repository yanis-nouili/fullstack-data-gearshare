# Test de mutation — séance 2

Exercice imposé (cours séance 2, section 8) : casser volontairement une règle métier et vérifier
que la suite de tests la détecte (passe au rouge). Fait à la main sur les 4 règles les plus
importantes du projet.

| # | Règle cassée | Fichier | Résultat attendu | Résultat observé |
|---|---|---|---|---|
| 1 | Validation croisée `date_fin > date_debut` désactivée | `app/schemas/reservation.py` | Les tests de validation deviennent rouges | OK — 2 tests rouges (`test_creer_reservation_date_fin_egale_date_debut_renvoie_422`, `test_creer_reservation_date_fin_avant_date_debut_renvoie_422`) : `assert 201 == 422` |
| 2 | Vérification `409` sur double annulation retirée | `app/routers/reservations.py` | Le test de double annulation devient rouge | OK — `test_annuler_reservation_deja_annulee_renvoie_409` rouge : `assert 200 == 409` |
| 3 | `exclude_unset=True` retiré du `PATCH /items/{id}` | `app/routers/items.py` | Le test de modification partielle devient rouge | OK — `test_modifier_partiellement_ne_touche_pas_aux_autres_champs` rouge — en réalité pire que prévu : FastAPI lève une `500 ResponseValidationError` car les champs non envoyés deviennent `None`, incompatibles avec `ItemRead` |
| 4 | Vérification `404` retirée sur `GET /items/{id}` absent | `app/routers/items.py` | Le test d'absence devient rouge | OK — `test_lire_item_absent_renvoie_404` rouge : `assert 200 == 404` |

Chaque mutation a été restaurée immédiatement après constat, et la suite complète repasse à
30 tests verts / 100% de couverture après restauration.

**Conclusion** : les 4 règles les plus critiques du projet sont bien protégées par au moins un
test qui échoue si la règle disparaît — ce n'est donc pas une suite qui "passe sans rien vérifier".
