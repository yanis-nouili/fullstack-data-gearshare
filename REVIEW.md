# Review : ressource `reservations` générée par Copilot

| Point de contrôle | OK / KO | Ce que j'ai corrigé |
|---|---|---|
| Les codes de statut correspondent à la spec (201, 404, 409) | OK | Aucune correction : `create_reservation` renvoie 201, `get_reservation`/`cancel_reservation` renvoient 404 si absente, `cancel_reservation` renvoie 409 si déjà annulée. |
| `response_model` présent sur les 4 routes | OK | Aucune correction nécessaire. |
| La validation `date_fin > date_debut` est bien dans le schéma Pydantic | OK | L'agent a utilisé `@model_validator(mode="after")` dans `ReservationCreate`, exactement comme demandé dans la spec, sans `if` dans le router. C'était le point le plus risqué de la spec et il a été traité correctement du premier coup. |
| Le router n'accède pas au stockage de `items` | OK | `RESERVATIONS_DB` est un dictionnaire indépendant déclaré dans `reservations.py`, aucun import de `items.py`. |
| Pas d'`async def` sans `await` | OK | Aucune route n'est déclarée `async`. |
| Aucune dépendance ajoutée dans `requirements.txt` (ou justifiée) | OK | `requirements.txt` inchangé ; `date` et `Literal` viennent de la stdlib. |
| Les routes littérales sont déclarées avant les routes paramétrées | OK | Ordre : `POST ""`, `GET ""`, `GET "/{reservation_id}"`, `POST "/{reservation_id}/annuler"`. |
| Le code renvoie une réponse cohérente pour `POST /reservations/999/annuler` | OK | 404, `"Réservation 999 introuvable"`. |

## Remarque additionnelle (hors tableau)

Sur `GET /reservations`, le paramètre `item_id` a été déclaré avec `Query(default=None, ge=1)` alors que
la spec ne demandait qu'un entier optionnel sans contrainte explicite. Ce n'est pas une erreur (un
`item_id` négatif ou nul n'a pas de sens métier), mais c'est une contrainte ajoutée de l'initiative de
l'agent, à valider. Elle est cohérente avec la convention déjà utilisée sur `items.py` (`Path(ge=1)`),
donc conservée telle quelle.

## Validation croisée des dates

Comparaison avec la solution de référence donnée dans le TP :

```python
@model_validator(mode="after")
def check_dates(self):
    if self.date_fin <= self.date_debut:
        raise ValueError("date_fin doit être postérieure à date_debut")
    return self
```

Code généré, fonctionnellement identique (nom de méthode différent : `validate_date_range` au lieu de
`check_dates`, sans impact).

## Tests effectués

Build + script de contrôle HTTP exécuté via `docker compose up --build` : création, filtre par
`item_id`, lecture par id, annulation, 404 sur id absent (lecture et annulation), 409 sur double
annulation, 422 sur `limit=0`/`limit=101`, 200 sur `limit=1`, 422 sur `date_fin == date_debut`. Tous les
contrôles passent.
