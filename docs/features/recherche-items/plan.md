# Plan d'implémentation — recherche et filtre sur la liste des objets

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-12 (recherche par titre), US-13 (filtre disponibilité).
- Hors plan : tri des résultats, recherche dans la description, pagination visible (voir
  section 5 de la fiche).

## 2. Décisions retenues

Reprise de la section 7 de la fiche : recherche sur le titre uniquement (déjà le comportement de
`GET /items`), case à cocher "Disponible seulement", message dédié en l'absence de résultat.

Décision technique supplémentaire : le formulaire frontend est en méthode `GET` (pas `POST`),
pour que la recherche produise une URL partageable/rechargeable (`/items?q=...&disponible=true`)
et reste cohérente avec le caractère idempotent d'une lecture.

Aucune modification côté backend : `ItemRepository.list`/`ItemService.list`/`GET /items`
acceptent déjà `q` et `disponible`.

## 3. Étapes

### Étape unique — Frontend : formulaire de recherche sur `/items`

- **Objectif** : exposer `q` et `disponible` depuis la page `/items`.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/templates/items/list.html`
- **Changements** :
  - `api_client.list_items` : ajoute les paramètres `q: str | None = None` et
    `disponible: bool | None = None`, transmis dans `params` seulement s'ils sont renseignés
    (même motif que `get_mes_reservations`, qui ne met `statut` dans `params` que s'il est
    fourni).
  - `list_items_page` (`frontend/app/routers/items.py`) : lit `q: str | None = None` et
    `disponible: bool | None = None` depuis la query string (paramètres de la fonction, FastAPI
    les résout automatiquement pour une route `GET`), les passe à `api_client.list_items`, et
    les repasse au template pour pré-remplir le formulaire (`q`, `disponible`).
  - `items/list.html` : ajoute un formulaire `method="get" action="/items"` avec un champ texte
    `name="q"` (valeur pré-remplie avec `{{ q or '' }}`) et une case à cocher
    `name="disponible" value="true"` (cochée si `{{ disponible }}` est vrai) ; bouton "Chercher".
    Distingue le message vide : si `items` est vide ET (`q` ou `disponible` renseigné),
    afficher "Aucun objet ne correspond à votre recherche." ; sinon garder le message actuel
    "Aucun objet pour le moment."
- **Tests** : aucun test automatisé possible (pas d'infra de test frontend dans ce projet,
  cohérent avec les features précédentes) ; couvert par la recette manuelle ci-dessous.
- **Vérification** :
  ```bash
  docker compose up -d
  curl "http://localhost:8080/items?q=velo"
  curl "http://localhost:8080/items?disponible=true"
  curl "http://localhost:8080/items?q=zzz_inexistant"
  ```

## 4. Traçabilité critères → tests

| Critère | Couverture |
|---|---|
| AC-12.1 | recette manuelle |
| AC-12.2 | recette manuelle |
| AC-12.3 | recette manuelle |
| AC-13.1 | recette manuelle |
| AC-13.2 | recette manuelle |
| AC-13.3 | recette manuelle |

Aucune route backend n'est modifiée (déjà testée par la suite existante côté `GET /items`) ;
cette feature est entièrement frontend, sans infra de test dédiée dans ce projet.

## 5. Migration et retour arrière

- Aucune migration. Revert = revert du commit de l'étape unique.

## 6. Recette manuelle

1. Visiter `/items` sans filtre : tous les objets apparaissent, comme avant cette feature.
2. Chercher un mot présent dans le titre d'un seul objet : seul cet objet apparaît, l'URL
   contient `?q=...`.
3. Chercher un mot absent de tous les titres : "Aucun objet ne correspond à votre recherche."
4. Vider la recherche et relancer : tous les objets réapparaissent.
5. Cocher "Disponible seulement" sans mot-clé : seuls les objets disponibles apparaissent.
6. Décocher le filtre : les objets indisponibles réapparaissent aussi.
7. Combiner un mot-clé et le filtre disponibilité : seuls les objets qui correspondent aux deux
   apparaissent.
8. Recharger la page avec l'URL `?q=...&disponible=true` directement (sans repasser par le
   formulaire) : le filtre est bien appliqué et le formulaire affiche les valeurs courantes.
