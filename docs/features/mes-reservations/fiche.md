# Fiche feature — mes-reservations

**Statut** : validée
**Auteurs** : Yanis (avec l'agent de cadrage)
**Date** : 2026-12-19

## 1. Le problème

Aujourd'hui, pour savoir où en sont ses prêts et ses emprunts (actifs, terminés, à clôturer, à
noter), un utilisateur doit retrouver et consulter chaque objet concerné un par un. Rien ne
permet de voir d'un coup d'œil l'ensemble de ses réservations ni les actions qui restent à
faire (clôturer un prêt rendu, laisser un avis).

- **Signal** : aucune route ni page ne retourne aujourd'hui "mes réservations" — `GET
  /reservations` existe mais ne filtre que par `item_id`, jamais par utilisateur.

## 2. L'hypothèse et la métrique

> *Si nous ajoutons une page qui regroupe toutes les réservations d'un utilisateur (en tant
> qu'emprunteur et en tant que propriétaire) avec les actions disponibles, alors les
> utilisateurs clôtureront leurs prêts et laisseront des avis plus rapidement après la fin
> effective d'une location.*

- **Métrique** : délai moyen entre la date de fin d'une réservation et sa clôture effective
  (passage au statut `terminee`), avant/après l'introduction de cette page.

## 3. Les utilisateurs concernés

- **Emprunteur** : veut suivre l'état de ses emprunts en cours et passés, et être rappelé qu'il
  peut laisser un avis une fois le prêt terminé.
- **Propriétaire** : veut suivre l'état des prêts de son matériel, clôturer ceux qui sont
  terminés, et noter l'emprunteur.

## 4. User stories et critères d'acceptation

### US-06 — Consulter mes réservations

En tant qu'utilisateur connecté, je veux voir la liste de mes réservations (mes emprunts et mes
prêts, dans deux sections séparées), afin de suivre leur état sans chercher objet par objet.

```text
AC-06.1  Given je suis connecté et j'ai au moins une réservation en tant qu'emprunteur
         When  je consulte la page "Mes réservations"
         Then  je vois la section "Mes emprunts" lister ces réservations (objet, dates, statut)

AC-06.2  Given je suis connecté et je possède au moins un objet ayant une réservation
         When  je consulte la page "Mes réservations"
         Then  je vois la section "Mes prêts" lister ces réservations (objet, emprunteur, dates,
               statut)

AC-06.3  Given je suis connecté et je n'ai aucune réservation (ni emprunt ni prêt)
         When  je consulte la page "Mes réservations"
         Then  chaque section affiche "Aucune réservation pour le moment"

AC-06.4  Given je ne suis pas connecté
         When  je tente d'accéder à la page "Mes réservations"
         Then  je suis redirigé vers la page de connexion

AC-06.5  Given une réservation d'un autre utilisateur, sans lien avec moi (ni emprunteur, ni
         propriétaire de l'objet)
         When  je consulte la page "Mes réservations"
         Then  cette réservation n'apparaît dans aucune de mes deux sections
```

### US-07 — Filtrer par statut

En tant qu'utilisateur connecté, je veux filtrer mes réservations par statut (active, terminée,
annulée), afin de me concentrer sur celles qui nécessitent une action ou de retrouver un
historique.

```text
AC-07.1  Given je consulte la page "Mes réservations" avec plusieurs statuts représentés
         When  je choisis un filtre de statut (ex. "active")
         Then  seules les réservations de ce statut s'affichent, dans les deux sections

AC-07.2  Given je consulte la page "Mes réservations" sans choisir de filtre
         When  la page se charge
         Then  je vois mes réservations actives et terminées, mais pas les annulées (masquées
               par défaut ; je peux les faire apparaître via le filtre)

AC-07.3  Given je filtre sur un statut pour lequel je n'ai aucune réservation
         When  le filtre est appliqué
         Then  la section concernée affiche "Aucune réservation pour le moment"
```

### US-08 — Agir directement depuis la liste

En tant qu'utilisateur connecté, je veux pouvoir clôturer, annuler, laisser un avis ou noter
l'emprunteur directement depuis la page "Mes réservations", afin de ne pas devoir retourner sur
la page de chaque objet pour agir.

```text
AC-08.1  Given une réservation active dont je suis le propriétaire, listée dans "Mes prêts"
         When  je clique sur "Clôturer"
         Then  son statut passe à "terminee", comme depuis la page de l'objet

AC-08.2  Given une réservation terminée dont je suis l'emprunteur, sans avis déjà laissé par moi
         When  j'utilise le formulaire "Laisser un avis" affiché sur cette ligne
         Then  l'avis est créé, comme depuis la page de l'objet

AC-08.3  Given une action refusée par le backend (ex. avis déjà laissé, réservation déjà
         clôturée par quelqu'un d'autre entre-temps)
         When  je tente cette action depuis la page "Mes réservations"
         Then  un message d'erreur clair s'affiche, sans faire disparaître le reste de la liste
```

## 5. Hors périmètre

Ce que cette version ne fait **pas**, volontairement.

- Pagination de la liste (toutes les réservations de l'utilisateur s'affichent sur une seule
  page) — à revoir si le volume devient un problème réel.
- Tri personnalisé (par date, par objet) au-delà de l'ordre par défaut et du filtre de statut.
- Notifications (email ou autre) pour rappeler une action en attente.
- Recherche ou filtre par objet/par autre utilisateur.
- Vue groupée par objet (cette page reste groupée par rôle — emprunts / prêts — pas par objet).

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Aucune. Réutilise `Reservation`, `Item`, `Avis` existants. |
| Modèle métier (règles, où elles sont vérifiées) | Nouvelle méthode de lecture dans `ReservationService` (ou le repository) pour récupérer les réservations d'un utilisateur selon son rôle (emprunteur / propriétaire). Aucune nouvelle règle d'écriture : les actions (clôturer, annuler, avis) réutilisent les services déjà existants et leurs règles d'autorisation. |
| API (routes, codes de statut) | `GET /reservations` ne filtre aujourd'hui que par `item_id` — à étendre (ou nouvelle route dédiée) pour filtrer par l'utilisateur authentifié, avec un paramètre de rôle (emprunteur/propriétaire) et de statut. |
| Autorisation (qui a le droit de quoi) | La liste ne doit jamais exposer les réservations d'un autre utilisateur : filtrage côté serveur sur l'identité tirée du jeton, jamais un `user_id` passé en paramètre de requête. |
| Frontend (écrans, formulaires) | Nouvelle page `/mes-reservations`, lien dans l'en-tête visible une fois connecté ; réutilise les formulaires d'action déjà existants (clôturer, annuler, avis) tels qu'affichés sur `items/detail.html`. |
| Prérequis absents de l'existant | **Aucune route ne permet aujourd'hui de récupérer "mes" réservations** (ni comme emprunteur, ni comme propriétaire à travers tous ses objets) — c'est le prérequis bloquant de l'US-06, à traiter en premier dans le plan. |

### 6.2. Risques

- **Sécurité** : le risque principal est qu'un filtrage mal fait expose les réservations d'un
  autre utilisateur. Le filtre doit être dérivé de l'identité du jeton (`CurrentUser`), jamais
  d'un paramètre de requête modifiable par le client — même principe que les séances
  précédentes.
- **Données existantes** : aucune, lecture seule sur des données déjà présentes.
- **Performance** : la section "Mes prêts" nécessite de retrouver toutes les réservations des
  objets dont l'utilisateur est propriétaire — jointure `Reservation` → `Item` filtrée sur
  `owner_id`, à faire en une seule requête plutôt qu'en itérant objet par objet (N+1).

### 6.3. Taille estimée

**S/M** — pas de nouvelle table ni de nouvelle règle métier d'écriture, mais une nouvelle
capacité de lecture filtrée par rôle côté backend, une nouvelle page frontend, et la
réutilisation (pas la réécriture) des actions existantes.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Comment exposer "mes réservations" côté API ? | Étendre `GET /reservations` avec des paramètres `role=emprunteur|proprietaire` dérivés du jeton | Créer une route dédiée `GET /reservations/mes-reservations` (ou deux routes séparées) | **B** — route dédiée, plus explicite et plus simple à proteger (jamais de paramètre `role` ou `user_id` client à vérifier, l'identité du jeton suffit à tout déterminer). |
| Filtre de statut : côté backend ou uniquement côté frontend ? | Paramètre de requête côté API (`?statut=active`) | Récupérer toute la liste et filtrer seulement à l'affichage (template) | **A** — évite de transférer et stocker en mémoire des réservations qu'on ne va pas afficher. |
| Les deux sections affichent-elles les réservations `annulee` par défaut ? | Oui, toutes par défaut (l'utilisateur filtre pour les cacher) | Non, masquées par défaut (l'utilisateur filtre pour les voir) | **B** — les réservations annulées n'appellent aucune action, les masquer par défaut concentre la page sur ce qui est utile ; l'utilisateur peut toujours les faire apparaître via le filtre. |

## 8. MVP et itérations suivantes

- **MVP** : US-06 (consulter mes réservations), US-07 (filtrer par statut), US-08 (agir
  directement depuis la liste).
- **V2** : pagination si le volume le justifie, tri par date/objet.
- **Plus tard / backlog** : notifications de rappel, recherche par objet ou par utilisateur.

## 9. Questions ouvertes

- *Résolu* : le cas limite d'auto-réservation (un utilisateur réserve son propre objet, déjà
  identifié en V2 "notation-emprunteur") est traité de la même façon ici : ignoré pour ce MVP,
  documenté comme limitation connue plutôt que traité (la réservation apparaîtrait alors dans
  les deux sections, sans garantie particulière).
