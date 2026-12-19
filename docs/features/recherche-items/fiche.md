# Fiche feature — recherche et filtre sur la liste des objets

**Statut** : validée
**Auteurs** : Yanis (avec l'agent de cadrage)
**Date** : 2026-12-19

## 1. Le problème

La page `/items` affiche tous les objets disponibles sans aucun moyen de les chercher ou de les
filtrer. Dès que le catalogue dépasse quelques objets, retrouver un objet précis demande de
parcourir toute la liste.

- **Signal** : `GET /items` accepte déjà `q` (recherche sur le titre) et `disponible` côté
  backend, mais rien côté frontend n'expose ces paramètres à l'utilisateur.

## 2. L'hypothèse et la métrique

> *Si nous permettons de chercher et filtrer les objets depuis la page `/items`, alors les
> utilisateurs trouveront plus vite un objet pertinent et consulteront plus de pages de détail
> par visite.*

- **Métrique** : proportion de visites sur `/items` qui utilisent la recherche/le filtre, et
  taux de clic vers une page de détail d'objet après une recherche.

## 3. Les utilisateurs concernés

- **Tout visiteur, connecté ou non** : `/items` est déjà une page publique ; la recherche et le
  filtre le restent.

## 4. User stories et critères d'acceptation

### US-12 — Chercher un objet par titre

En tant que visiteur, je veux chercher un objet par son titre, afin de le retrouver sans
parcourir toute la liste.

```text
AC-12.1  Given je suis sur la page des objets
         When  je saisis un mot présent dans le titre d'un objet et je lance la recherche
         Then  seuls les objets dont le titre contient ce mot apparaissent

AC-12.2  Given je lance une recherche
         When  aucun objet ne correspond
         Then  je vois "Aucun objet ne correspond à votre recherche."

AC-12.3  Given j'ai lancé une recherche
         When  je vide le champ et relance la recherche
         Then  je revois tous les objets, comme avant toute recherche
```

### US-13 — Filtrer les objets disponibles

En tant que visiteur, je veux filtrer les objets pour ne voir que ceux disponibles, afin de ne
pas perdre de temps sur des objets que je ne peux pas réserver.

```text
AC-13.1  Given je suis sur la page des objets
         When  je coche "Disponible seulement" et je lance la recherche
         Then  seuls les objets disponibles apparaissent

AC-13.2  Given le filtre "Disponible seulement" est coché
         When  je le décoche et je relance la recherche
         Then  je revois aussi les objets indisponibles

AC-13.3  Given je combine un mot-clé et le filtre "Disponible seulement"
         When  je lance la recherche
         Then  seuls les objets qui correspondent aux deux critères apparaissent
```

## 5. Hors périmètre

Ce que cette version ne fait **pas**, volontairement.

- Recherche dans la description de l'objet (seulement le titre, cohérent avec ce que fait déjà
  le backend).
- Tri des résultats (par prix, par note, etc.).
- Pagination au-delà de la limite actuelle (`limit=20`, déjà une limitation existante,
  indépendante de cette feature).
- Suggestions de recherche, autocomplétion, historique de recherche.
- Filtre par tarif ou par catégorie (pas de notion de catégorie dans le modèle actuel).

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Aucun. |
| Modèle métier (règles, où elles sont vérifiées) | Aucun changement : `ItemRepository.list`/`ItemService.list` supportent déjà `q` et `disponible`. |
| API (routes, codes de statut) | Aucun changement : `GET /items` accepte déjà `q` et `disponible` en paramètres de requête optionnels. |
| Autorisation (qui a le droit de quoi) | Aucune : page publique, comme aujourd'hui. |
| Frontend (écrans, formulaires) | `list_items_page` (`frontend/app/routers/items.py`) doit lire `q`/`disponible` depuis la query string et les transmettre à `api_client.list_items`, qui doit accepter ces deux paramètres (aujourd'hui seul `limit` est exposé). Ajouter un formulaire `GET` sur `items/list.html` pré-rempli avec la recherche courante. |
| Prérequis absents de l'existant | Aucun : la capacité backend existe déjà entièrement, seul le frontend doit l'exposer. |

### 6.2. Risques

- **Sécurité** : aucun — lecture seule, page déjà publique, mêmes paramètres déjà acceptés par
  le backend aujourd'hui (pas de nouvelle surface d'attaque).
- **Données existantes** : aucune.
- **Performance** : la recherche backend (`ILIKE` sur `titre`) est déjà en place ; pas d'index
  dédié pour le moment, volume de données trop faible pour que ce soit nécessaire.

### 6.3. Taille estimée

**XS** — aucun changement de modèle, de service ou de route backend ; uniquement relier un
formulaire frontend à une capacité déjà existante.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Portée de la recherche texte | Titre uniquement | Titre et description | **A** — cohérent avec ce que fait déjà le backend, aucun changement de requête nécessaire. |
| Présentation du filtre de disponibilité | Case à cocher "Disponible seulement" | Menu déroulant Tous / Disponible / Indisponible | **A** — plus simple, couvre le besoin principal (ne pas perdre de temps sur l'indisponible). |
| Message en l'absence de résultat | Message dédié "Aucun objet ne correspond à votre recherche." | Réutiliser le message existant "Aucun objet pour le moment" | **A** — évite l'ambiguïté entre "aucun objet n'existe" et "le filtre est trop restrictif". |

## 8. MVP et itérations suivantes

- **MVP** : US-12 (recherche par titre), US-13 (filtre disponibilité).
- **V2** : tri des résultats, recherche dans la description.
- **Plus tard / backlog** : pagination visible, catégories, autocomplétion.

## 9. Questions ouvertes

- Aucune à ce stade.
