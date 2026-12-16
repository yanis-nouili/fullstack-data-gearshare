# Fiche feature — avis

**Statut** : validée
**Auteurs** : Yanis (avec l'agent planificateur de cadrage)
**Date** : 2026-12-16

## 1. Le problème

Les emprunteurs hésitent à emprunter du matériel à un préteur qu'ils ne connaissent pas, faute
de moyen de juger s'il est fiable (objet conforme à l'annonce, remis à temps, etc.). Les
préteurs, de leur côté, n'ont aucun moyen de se construire une réputation qui les
distinguerait.

- **Signal** : lors d'une enquête auprès des utilisateurs de GearShare, 6 utilisateurs sur 10
  disent hésiter à emprunter du matériel à quelqu'un qu'ils ne connaissent pas.

## 2. L'hypothèse et la métrique

> *Si nous affichons une note moyenne et un nombre d'avis sur chaque annonce, alors les
> emprunteurs réserveront plus volontiers du matériel auprès de préteurs qu'ils ne connaissent
> pas, et mèneront ces réservations à terme plutôt que de les annuler.*

- **Métrique** : taux de réservations qui passent de `active` à `terminee` (plutôt que
  `annulee`), comparé avant/après l'introduction des avis.

## 3. Les utilisateurs concernés

- **Emprunteur** : veut pouvoir juger un préteur avant de réserver, et laisser un avis après
  usage pour aider les prochains emprunteurs.
- **Préteur (propriétaire du matériel)** : veut clôturer un prêt terminé, et peut construire une
  réputation si ses prêts sont bien notés.

## 4. User stories et critères d'acceptation

### US-01 — Clôturer un prêt

En tant que propriétaire d'un objet, je veux clôturer une réservation active une fois le
matériel rendu, afin que l'emprunteur puisse y laisser un avis.

```text
AC-01.1  Given une réservation active dont je suis le propriétaire de l'objet
         When  je la clôture
         Then  son statut passe à "terminee"

AC-01.2  Given une réservation dont je ne suis pas le propriétaire de l'objet (ni l'emprunteur)
         When  je tente de la clôturer
         Then  je reçois 403

AC-01.3  Given une réservation déjà "annulee" ou déjà "terminee"
         When  le propriétaire tente de la clôturer
         Then  je reçois 409 (conflit métier)

AC-01.4  Given une requête non authentifiée
         When  elle tente de clôturer une réservation
         Then  elle reçoit 401

AC-01.5  Given un identifiant de réservation inexistant
         When  le propriétaire tente de la clôturer
         Then  il reçoit 404
```

### US-02 — Laisser un avis

En tant qu'emprunteur, je veux laisser une note et un commentaire optionnel sur une réservation
terminée, afin d'aider les futurs emprunteurs à juger le préteur et l'objet.

```text
AC-02.1  Given une réservation "terminee" dont je suis l'emprunteur, sans avis existant
         When  je laisse un avis avec une note entre 1 et 5 (et un commentaire optionnel)
         Then  l'avis est créé et associé à cette réservation

AC-02.2  Given une réservation "terminee" dont je suis l'emprunteur, ayant déjà un avis
         When  je tente de laisser un second avis sur cette réservation
         Then  je reçois 409 (un seul avis par réservation)

AC-02.3  Given une réservation dont je ne suis pas l'emprunteur (ou dont je suis le propriétaire)
         When  je tente d'y laisser un avis
         Then  je reçois 403

AC-02.4  Given une réservation qui n'est pas encore "terminee" (statut "active" ou "annulee")
         When  l'emprunteur tente d'y laisser un avis
         Then  je reçois 409 (prêt non terminé)

AC-02.5  Given une note hors de l'intervalle 1 à 5
         When  l'emprunteur tente de laisser cet avis
         Then  je reçois 422 (donnée invalide)

AC-02.6  Given une requête non authentifiée
         When  elle tente de laisser un avis
         Then  elle reçoit 401

AC-02.7  Given un identifiant de réservation inexistant
         When  un utilisateur tente d'y laisser un avis
         Then  il reçoit 404
```

### US-03 — Voir la réputation d'un objet

En tant que visiteur (connecté ou non), je veux voir la note moyenne et le nombre d'avis d'un
objet sur son annonce, afin de juger de la confiance à accorder au préteur avant de réserver.

```text
AC-03.1  Given un objet ayant au moins un avis
         When  je consulte son annonce
         Then  je vois la note moyenne (arrondie à une décimale) et le nombre d'avis

AC-03.2  Given un objet sans aucun avis
         When  je consulte son annonce
         Then  je vois "Pas encore d'avis" (aucune note affichée)
```

## 5. Hors périmètre

Ce que cette version ne fait **pas**, volontairement.

- Modification ou suppression d'un avis après publication.
- Notation de l'emprunteur par le préteur (sens inverse) — voir V2.
- Modération des avis (signalement, suppression par un admin).
- Notifications (email ou autre) à la publication d'un avis.
- Tri ou filtre des objets par note moyenne dans la liste des objets.
- Clôture automatique d'une réservation à la date de fin : elle reste toujours manuelle, à
  l'initiative du propriétaire.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Nouvelle table `avis` : `id`, `reservation_id` (FK, `UNIQUE`), `note` (`CHECK` 1-5), `commentaire` (nullable), `created_at`. |
| Modèle métier (règles, où elles sont vérifiées) | `ReservationService.cloturer()` (nouveau) ; `AvisService` (nouveau) : un seul avis par réservation, réservation `terminee` requise, auteur = emprunteur. |
| API (routes, codes de statut) | `PATCH /reservations/{id}` existe déjà pour l'annulation — ajouter une action de clôture (nouvelle route ou valeur d'action) ; `POST /reservations/{id}/avis` ; `GET /items/{id}` enrichi avec moyenne et nombre d'avis. |
| Autorisation (qui a le droit de quoi) | Clôturer : propriétaire de l'objet uniquement. Laisser un avis : emprunteur de la réservation uniquement. |
| Frontend (écrans, formulaires) | Bouton "Clôturer" sur la page de détail réservation (vue propriétaire) ; formulaire d'avis sur une réservation terminée (vue emprunteur) ; affichage note/nombre d'avis sur la page objet. |
| Prérequis absents de l'existant | **Aucune route ne permet aujourd'hui de passer une réservation au statut "terminee"** : le statut existe dans la contrainte CHECK du modèle mais n'est jamais atteint par le code actuel. C'est un prérequis de l'US-01, à traiter en premier dans le plan. |

### 6.2. Risques

- **Sécurité** : s'assurer que seul l'emprunteur réel (tiré du jeton, jamais du corps de la
  requête) peut laisser un avis, et que seul le propriétaire réel peut clôturer — même schéma
  d'autorisation que la séance 5.
- **Données existantes** : aucune réservation existante n'est actuellement `terminee` (le statut
  n'est jamais écrit) ; la migration n'a donc aucune donnée historique à traiter.
- **Performance** : calcul de la moyenne à la lecture (pas de colonne dénormalisée) — acceptable
  au volume actuel, à surveiller si le nombre d'avis par objet grandit beaucoup.

### 6.3. Taille estimée

**M** — une nouvelle table avec contraintes, une nouvelle règle métier (clôture) qui est un
prérequis bloquant, deux nouvelles routes protégées, un calcul agrégé, et du frontend sur deux
écrans (détail réservation + détail objet).

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Qui peut clôturer une réservation ? | Le propriétaire de l'objet uniquement | L'emprunteur peut aussi clôturer | **A** — c'est le propriétaire qui récupère le matériel, c'est lui qui constate que le prêt est fini. |
| Qui peut laisser un avis ? | L'emprunteur uniquement | Les deux parties (avis croisés) | **A pour le MVP** — l'avis croisé (noter l'emprunteur) est renvoyé à la V2 pour ne pas complexifier l'autorisation et l'unicité dès cette itération. |
| Un avis est-il modifiable ? | Non, figé après création | Oui, modifiable par son auteur | **A** — évite la gestion de l'historique de modification et les litiges "l'avis a changé après coup" ; hors périmètre explicite. |
| Calcul de la note moyenne | À la lecture (agrégation SQL) | Dénormalisée (colonne mise à jour à chaque avis) | **A** — volume de données actuel faible, pas besoin de dénormaliser maintenant ; réévaluable en V2 si besoin de performance. |
| Affichage sans avis | "Pas encore d'avis", aucune note | Section masquée entièrement | **A** — reste visible que la fonctionnalité existe, incite à être le premier à noter. |

## 8. MVP et itérations suivantes

- **MVP** : US-01 (clôturer un prêt), US-02 (laisser un avis), US-03 (voir la réputation).
- **V2** : notation de l'emprunteur par le préteur (avis croisé) ; voir les questions ouvertes
  sur l'autorisation et l'unicité que cela poserait.
- **Plus tard / backlog** : modération des avis, notifications, tri des objets par note,
  clôture automatique à la date de fin avec rappel au propriétaire.

## 9. Questions ouvertes

- Faut-il un délai de grâce après clôture pendant lequel l'emprunteur n'a plus accès à l'objet,
  ou l'accès redevient-il immédiatement disponible pour d'autres réservations ?
- En V2 (avis croisé), la contrainte d'unicité (un avis par réservation) devra-t-elle devenir
  "un avis par réservation et par rôle" (un de l'emprunteur, un du préteur) ?
