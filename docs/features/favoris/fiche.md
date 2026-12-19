# Fiche feature — favoris

**Statut** : validée
**Auteurs** : Yanis (avec l'agent de cadrage)
**Date** : 2026-12-19

## 1. Le problème

Quand un utilisateur repère un objet intéressant mais n'est pas encore prêt à le réserver, rien
ne lui permet de le retrouver facilement plus tard : il doit refaire une recherche ou parcourir
à nouveau toute la liste des objets.

- **Signal** : aucune route ni modèle ne permet aujourd'hui de "mettre de côté" un objet sans le
  réserver immédiatement.

## 2. L'hypothèse et la métrique

> *Si nous permettons de marquer un objet comme favori, alors les utilisateurs reviendront plus
> souvent consulter GearShare et transformeront davantage de consultations en réservations.*

- **Métrique** : taux de réservations effectuées sur un objet précédemment mis en favori par le
  même utilisateur, comparé au taux de réservation global.

## 3. Les utilisateurs concernés

- **Visiteur connecté** : veut marquer un objet comme favori pour le retrouver plus tard, le
  retirer de ses favoris, et consulter la liste de ses objets favoris.

## 4. User stories et critères d'acceptation

### US-09 — Ajouter un objet à mes favoris

En tant qu'utilisateur connecté, je veux marquer un objet comme favori, afin de le retrouver
facilement plus tard sans avoir à le rechercher à nouveau.

```text
AC-09.1  Given je suis connecté et je consulte un objet dont je ne suis pas propriétaire
         When  je le marque comme favori
         Then  il apparaît dans la liste de mes favoris

AC-09.2  Given j'ai déjà marqué cet objet comme favori
         When  je tente de le marquer une seconde fois
         Then  je reçois 409 (déjà en favori)

AC-09.3  Given je suis propriétaire de l'objet
         When  je tente de le marquer comme favori
         Then  je reçois 403

AC-09.4  Given je ne suis pas connecté
         When  je tente de marquer un objet comme favori
         Then  je reçois 401

AC-09.5  Given un identifiant d'objet inexistant
         When  je tente de le marquer comme favori
         Then  je reçois 404
```

### US-10 — Retirer un objet de mes favoris

En tant qu'utilisateur connecté, je veux retirer un objet de mes favoris, afin de ne garder que
ceux qui m'intéressent encore.

```text
AC-10.1  Given un objet présent dans mes favoris
         When  je le retire
         Then  il n'apparaît plus dans la liste de mes favoris

AC-10.2  Given un objet absent de mes favoris
         When  je tente de le retirer
         Then  je reçois 404

AC-10.3  Given je ne suis pas connecté
         When  je tente de retirer un favori
         Then  je reçois 401
```

### US-11 — Consulter mes favoris

En tant qu'utilisateur connecté, je veux voir la liste de mes objets favoris, afin de les
retrouver sans les rechercher à nouveau.

```text
AC-11.1  Given j'ai au moins un objet en favori
         When  je consulte la page de mes favoris
         Then  je vois la liste de ces objets (titre, tarif, disponibilité, réputation)

AC-11.2  Given je n'ai aucun favori
         When  je consulte la page de mes favoris
         Then  je vois "Aucun favori pour le moment"

AC-11.3  Given je ne suis pas connecté
         When  je tente de consulter la page de mes favoris
         Then  je suis redirigé vers la page de connexion

AC-11.4  Given un autre utilisateur a mis des objets en favori
         When  je consulte la page de mes favoris
         Then  je ne vois jamais les favoris de cet autre utilisateur
```

## 5. Hors périmètre

Ce que cette version ne fait **pas**, volontairement.

- Notification quand un objet favori redevient disponible ou change de tarif.
- Tri ou classement des favoris (ordre d'ajout uniquement).
- Partage de sa liste de favoris avec d'autres utilisateurs.
- Favoris sur un objet qu'on possède soi-même (refusé explicitement, voir AC-09.3).
- Compteur public du nombre de fois qu'un objet a été mis en favori (visible par le
  propriétaire ou les autres utilisateurs).

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Nouvelle table `favoris` : `id`, `user_id` (FK `users`, cascade), `item_id` (FK `items`, cascade), `created_at`. `UNIQUE(user_id, item_id)` pour empêcher le doublon. |
| Modèle métier (règles, où elles sont vérifiées) | Nouveau `FavoriService` : refuser un favori sur son propre objet, refuser un doublon, autoriser même si l'objet est indisponible. |
| API (routes, codes de statut) | `POST /items/{id}/favori` (ajouter), `DELETE /items/{id}/favori` (retirer), `GET /favoris` (lister les miens). |
| Autorisation (qui a le droit de quoi) | Toute action sur les favoris nécessite d'être connecté ; la liste ne renvoie jamais que les favoris de l'utilisateur authentifié (jamais un `user_id` passé en paramètre). |
| Frontend (écrans, formulaires) | Bouton "Ajouter aux favoris" / "Retirer des favoris" sur la page de détail d'un objet ; nouvelle page `/favoris` listant les objets favoris, lien dans l'en-tête. |
| Prérequis absents de l'existant | Aucun : `Item` et `User` existent déjà avec les relations nécessaires pour construire la nouvelle table de liaison. |

### 6.2. Risques

- **Sécurité** : la liste des favoris ne doit jamais exposer ceux d'un autre utilisateur —
  filtrage dérivé du jeton authentifié, jamais d'un paramètre `user_id` côté client. Même
  principe que les séances précédentes et que la feature "mes-reservations".
- **Données existantes** : aucune, nouvelle table vide à la création.
- **Performance** : volume attendu faible (quelques dizaines de favoris par utilisateur au
  maximum) ; pas de pagination nécessaire pour le MVP.

### 6.3. Taille estimée

**S** — une nouvelle table simple avec une seule contrainte d'unicité, pas de règle métier
complexe, deux routes d'écriture et une de lecture, un bouton et une page côté frontend.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Représentation API d'ajout/retrait | Deux routes dédiées `POST`/`DELETE /items/{id}/favori` | Une seule route `PUT /items/{id}/favori` avec un corps `{"favori": true/false}` | **A** — plus explicite et cohérent avec le style déjà utilisé ailleurs dans le projet. |
| Affichage des favoris sur objets indisponibles | Affichés normalement dans la liste des favoris, avec leur statut | Masqués ou mis en évidence différemment tant qu'ils sont indisponibles | **A** — même présentation que les autres favoris, pas de bénéfice fonctionnel clair à distinguer visuellement pour ce MVP. |

## 8. MVP et itérations suivantes

- **MVP** : US-09 (ajouter), US-10 (retirer), US-11 (consulter).
- **V2** : notification de redisponibilité, tri des favoris.
- **Plus tard / backlog** : partage de liste, compteur public de favoris sur un objet.

## 9. Questions ouvertes

- Aucune à ce stade.
