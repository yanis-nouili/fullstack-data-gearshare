# Fiche feature — notation de l'emprunteur (V2 de la feature avis)

**Statut** : validée
**Auteurs** : Yanis (avec l'agent de cadrage)
**Date** : 2026-12-16

## 1. Le problème

Depuis la feature "avis" (V1), seul l'emprunteur peut noter le préteur/l'objet. Le préteur n'a
aucun moyen de se protéger contre un mauvais emprunteur (objet rendu en retard, abîmé, ou
réservation jamais honorée) : il n'a aucune trace visible du comportement passé d'un emprunteur
avant d'accepter de lui prêter du matériel.

- **Signal** : système de confiance actuellement asymétrique (seul le préteur est évalué),
  alors que le risque existe dans les deux sens.

## 2. L'hypothèse et la métrique

> *Si les préteurs peuvent noter les emprunteurs après un prêt, alors ils accepteront plus
> volontiers de prêter à des emprunteurs inconnus ayant déjà de bons avis, et le nombre de
> prêts avec incident (retard, dégât) diminuera.*

- **Métrique** : même métrique que la V1 (taux de réservations menées à `terminee` plutôt
  qu'`annulee`), suivie séparément pour les emprunteurs ayant au moins un avis reçu.

## 3. Les utilisateurs concernés

- **Préteur (propriétaire du matériel)** : veut noter l'emprunteur après un prêt terminé, et
  veut pouvoir consulter la réputation d'un emprunteur avant de lui prêter.
- **Emprunteur** : subit la notation, et bénéficie d'une réputation s'il est fiable.

## 4. User stories et critères d'acceptation

### US-04 — Noter l'emprunteur

En tant que propriétaire d'un objet, je veux noter l'emprunteur d'une réservation terminée,
afin de signaler son comportement aux autres préteurs.

```text
AC-04.1  Given une réservation terminee dont je suis le proprietaire de l'objet, sans avis
         "proprietaire" existant pour cette reservation
         When  je note l'emprunteur (1 a 5, commentaire optionnel)
         Then  l'avis est cree, associe a cette reservation avec le role "proprietaire"

AC-04.2  Given une reservation terminee ayant deja un avis "proprietaire"
         When  je tente de noter a nouveau le meme emprunteur sur cette reservation
         Then  je reçois 409

AC-04.3  Given une reservation dont je ne suis pas le proprietaire de l'objet (ou dont je
         suis l'emprunteur)
         When  je tente de noter l'emprunteur
         Then  je reçois 403

AC-04.4  Given une reservation qui n'est pas "terminee"
         When  le proprietaire tente de noter l'emprunteur
         Then  je reçois 409

AC-04.5  Given une note hors de l'intervalle 1 a 5
         When  le proprietaire tente de la soumettre
         Then  je reçois 422

AC-04.6  Given une requete non authentifiee
         When  elle tente de noter un emprunteur
         Then  elle reçoit 401

AC-04.7  Given un identifiant de reservation inexistant
         When  un utilisateur tente d'y noter l'emprunteur
         Then  il reçoit 404
```

### US-05 — Voir la réputation d'un emprunteur

En tant que propriétaire d'un objet, je veux voir la note moyenne et le nombre d'avis reçus par
un emprunteur, afin de décider si je lui fais confiance avant un prêt.

```text
AC-05.1  Given un emprunteur ayant reçu au moins un avis "proprietaire"
         When  je consulte sa fiche
         Then  je vois sa note moyenne (arrondie a une decimale) et le nombre d'avis reçus

AC-05.2  Given un emprunteur n'ayant reçu aucun avis
         When  je consulte sa fiche
         Then  je vois "Pas encore d'avis"
```

## 5. Hors périmètre

- Modification ou suppression d'un avis après publication (comme en V1).
- Modération des avis.
- Notifications a la publication d'un avis sur l'emprunteur.
- Tri ou filtre des emprunteurs par note dans une quelconque liste.
- Un système d'acceptation/refus de réservation par le préteur basé sur la réputation :
  l'emprunteur reste libre de réserver, la réputation est seulement consultative.
- Fusionner ou confondre la réputation de l'objet (V1, avis "emprunteur") et celle de la
  personne-emprunteur (V2, avis "proprietaire") : ce sont deux réputations distinctes, jamais
  mélangées dans un même calcul.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Table `avis` existante modifiée : nouvelle colonne `role` (`CHECK role IN ('emprunteur', 'proprietaire')`), `UNIQUE(reservation_id)` remplacée par `UNIQUE(reservation_id, role)`. Migration avec backfill (`role='emprunteur'` pour les lignes existantes) avant de poser la contrainte `NOT NULL`. |
| Modèle métier (règles, où elles sont vérifiées) | `AvisService.creer()` existant modifié pour accepter un `role`, avec la vérification d'auteur qui dépend du rôle (`emprunteur` → auteur = `borrower_id` ; `proprietaire` → auteur = `item.owner_id`). Nouvelle méthode `AvisRepository.stats_for_emprunteur(user_id)`, symétrique de `stats_for_item` mais filtrée sur `role == 'proprietaire'` et jointe sur `reservations.borrower_id`. |
| API (routes, codes de statut) | `POST /reservations/{id}/avis` existant : le `role` de l'avis créé est déduit du jeton (auteur = propriétaire → `role=proprietaire`, auteur = emprunteur → `role=emprunteur`), pas un champ envoyé par le client. Nouvelle route `GET /users/{id}/reputation` (ou champ ajouté à `UserRead`) pour exposer la réputation d'un emprunteur. |
| Autorisation (qui a le droit de quoi) | Noter l'emprunteur : propriétaire de l'objet uniquement. Voir la réputation d'un emprunteur : authentifié (pas forcément en lien avec lui) — à trancher en section 7. |
| Frontend (écrans, formulaires) | Formulaire "Noter l'emprunteur" sur la page de détail réservation (vue propriétaire), symétrique du formulaire "Laisser un avis" existant. Affichage de la réputation emprunteur quelque part visible par le propriétaire (section 7). |
| Prérequis absents de l'existant | Aucun : la route `POST /reservations/{id}/avis` et la clôture existent déjà (V1). |

### 6.2. Risques

- **Sécurité** : bien vérifier que le `role` de l'avis est déduit du jeton et de la relation
  réelle à la réservation (jamais un champ fourni par le client), pour qu'un propriétaire ne
  puisse pas se faire passer pour l'emprunteur et inversement sur la même réservation.
- **Données existantes** : les avis V1 déjà en base (réels, créés en séance 6) doivent tous
  devenir `role='emprunteur'` sans perte ni doublon — la migration doit être testée sur une
  copie des données existantes avant d'être jouée.
- **Performance** : une requête agrégée de plus par consultation de réputation emprunteur,
  comme pour la réputation d'objet ; volume faible, pas de souci à ce stade.

### 6.3. Taille estimée

**S/M** — réutilise largement la structure de la V1 (même table, mêmes mécanismes
d'autorisation), l'essentiel du travail est la migration (ajout de colonne + changement de
contrainte avec backfill) et la nouvelle requête de réputation emprunteur.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Qui peut voir la réputation d'un emprunteur ? | N'importe quel utilisateur authentifié | Seulement un propriétaire ayant une réservation en cours avec cet emprunteur | **A** — simplicité, cohérent avec la réputation d'objet (V1) déjà publique à tout authentifié. |
| Où afficher la réputation emprunteur côté frontend ? | Sur une page emprunteur dédiée (ex. `/users/{id}`) | Directement dans la liste des réservations à venir sur la page de l'objet | **B** — pas de nouvelle page, le propriétaire voit l'info au bon endroit (quand il regarde ses réservations). |
| Le `role` est-il une colonne texte avec `CHECK`, ou une vraie énumération SQL (`ENUM` Postgres) ? | Colonne `String` + `CheckConstraint` (cohérent avec `Reservation.statut` déjà fait ainsi) | Type `ENUM` Postgres natif | **A** — cohérence avec le choix déjà fait pour `Reservation.statut` dans ce projet. |

## 8. MVP et itérations suivantes

- **MVP (cette V2)** : US-04 (noter l'emprunteur), US-05 (voir la réputation d'un emprunteur).
- **Plus tard / backlog** : empêcher une nouvelle réservation si la réputation de l'emprunteur
  est trop basse (nécessiterait un seuil métier à définir) ; notifications.

## 9. Questions ouvertes

- Qui peut consulter la réputation d'un emprunteur (section 7) ?
- Faut-il empêcher un propriétaire de réserver puis de se noter lui-même via un compte
  secondaire pour gonfler sa propre réputation d'emprunteur ? (hors périmètre technique pur,
  mais à noter comme risque d'abus futur si le système grandit).
