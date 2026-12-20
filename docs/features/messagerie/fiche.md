# Fiche feature — messagerie (type Vinted)

**Statut** : validée
**Auteurs** : Yanis (avec l'agent de cadrage)
**Date** : 2026-12-20

## 1. Le problème

Aujourd'hui, pour poser une question sur un objet (état, horaires de retrait, négociation) avant
de réserver, un utilisateur n'a aucun moyen de contacter le propriétaire depuis l'application.

- **Signal** : aucun modèle ni route ne permet d'échanger un message entre deux utilisateurs ;
  le seul contact possible passe par une réservation déjà créée, ce qui est trop tardif pour
  poser une question en amont.

## 2. L'hypothèse et la métrique

> *Si nous permettons de contacter le propriétaire d'un objet avant de réserver, alors plus
> d'utilisateurs intéressés iront jusqu'à la réservation, au lieu d'abandonner faute de pouvoir
> poser leurs questions.*

- **Métrique** : taux de réservation sur les objets ayant reçu au moins un message, comparé au
  taux de réservation global.

## 3. Les utilisateurs concernés

- **Visiteur connecté intéressé par un objet** : veut contacter le propriétaire, et continuer
  l'échange plus tard.
- **Propriétaire contacté** : veut voir les messages reçus et y répondre.

## 4. User stories et critères d'acceptation

### US-14 — Contacter le propriétaire d'un objet

En tant qu'utilisateur connecté, je veux envoyer un message au propriétaire d'un objet qui n'est
pas le mien, afin de lui poser une question avant de réserver.

```text
AC-14.1  Given je suis connecté et je consulte un objet dont je ne suis pas propriétaire
         When  j'envoie un message
         Then  il apparaît dans la conversation entre moi et le propriétaire pour cet objet

AC-14.2  Given je suis le propriétaire de l'objet
         When  je tente de m'envoyer un message sur mon propre objet
         Then  je reçois 403

AC-14.3  Given je ne suis pas connecté
         When  je tente d'envoyer un message
         Then  je reçois 401

AC-14.4  Given un identifiant d'objet inexistant
         When  je tente d'envoyer un message a son sujet
         Then  je reçois 404

AC-14.5  Given je tente d'envoyer un message vide ou de plus de 2000 caractères
         When  je l'envoie
         Then  je reçois 422
```

### US-15 — Poursuivre une conversation déjà commencée

En tant qu'utilisateur (initiateur ou propriétaire contacté), je veux répondre dans une
conversation existante, afin de poursuivre l'échange.

```text
AC-15.1  Given une conversation existe déjà entre moi et une autre personne à propos d'un objet
         When  j'envoie un nouveau message
         Then  il s'ajoute à la suite des précédents dans la même conversation

AC-15.2  Given une conversation existe entre deux autres utilisateurs
         When  je ne fais partie ni de l'un ni de l'autre
         Then  je ne peux ni la lire ni y écrire (403)
```

### US-16 — Consulter mes conversations

En tant qu'utilisateur connecté, je veux voir la liste de mes conversations (que j'aie
initié ou été contacté), afin de retrouver facilement mes échanges.

```text
AC-16.1  Given j'ai au moins une conversation, comme initiateur ou comme contacté
         When  je consulte la page "Mes messages"
         Then  je vois la liste de mes conversations (objet concerné, autre interlocuteur,
               dernier message)

AC-16.2  Given je n'ai aucune conversation
         When  je consulte la page "Mes messages"
         Then  je vois "Vous n'avez aucune conversation pour le moment."

AC-16.3  Given je ne suis pas connecté
         When  je tente de consulter "Mes messages"
         Then  je suis redirigé vers la page de connexion

AC-16.4  Given une conversation entre deux autres utilisateurs
         When  je consulte ma propre liste de conversations
         Then  je ne la vois jamais
```

## 5. Hors périmètre

Ce que cette version ne fait **pas**, volontairement.

- Modification ou suppression d'un message après envoi (US-14, décidé explicitement).
- Notifications (email, badge "non lu") à l'arrivée d'un nouveau message.
- Conversation générale entre deux utilisateurs indépendante de tout objet (une conversation est
  toujours liée à un objet précis, décidé explicitement).
- Blocage d'un utilisateur, modération, signalement d'un message abusif.
- Pièces jointes, mise en forme du texte.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Deux nouvelles tables : `conversations(id, item_id, initiateur_id, created_at)` avec `UNIQUE(item_id, initiateur_id)`, et `messages(id, conversation_id, auteur_id, contenu, created_at)`. FK cascade sur `items`/`users`. |
| Modèle métier (règles, où elles sont vérifiées) | Nouveau `MessagerieService` : refuser un message sur son propre objet (403), refuser un contenu vide/trop long (422 via schéma), vérifier que seuls les deux participants d'une conversation peuvent la lire/y écrire (403 sinon), 404 si l'item n'existe pas. |
| API (routes, codes de statut) | `POST /items/{id}/messages` (créer la conversation si besoin, ou ajouter un message à la conversation existante), `GET /conversations` (lister les miennes), `GET /conversations/{id}/messages` (lire le fil). |
| Autorisation (qui a le droit de quoi) | Toute action nécessite d'être connecté ; la liste de conversations et la lecture d'un fil sont toujours dérivées de l'identité du jeton, jamais d'un paramètre client. |
| Frontend (écrans, formulaires) | Formulaire "Contacter le propriétaire" sur la page de détail d'un objet (masqué pour le propriétaire) ; nouvelle page `/messages` listant les conversations ; nouvelle page de fil `/messages/{conversation_id}` avec l'historique et un formulaire d'envoi ; lien dans l'en-tête. |
| Prérequis absents de l'existant | Aucun : `Item` et `User` existent déjà avec tout le nécessaire pour construire les deux nouvelles tables. |

### 6.2. Risques

- **Sécurité** : point le plus sensible de cette feature — un fil de conversation ne doit être
  lisible/inscriptible que par ses deux participants (l'initiateur et le propriétaire de
  l'objet au moment de la création de la conversation), jamais par un tiers, même authentifié.
- **Données existantes** : aucune, deux nouvelles tables vides à la création.
- **Performance** : volume attendu faible pour ce projet ; pas de pagination du fil de messages
  nécessaire pour le MVP.

### 6.3. Taille estimée

**M** — deux tables liées (plutôt qu'une), une règle d'autorisation à deux participants (plus
subtile que les règles à un seul propriétaire déjà rencontrées), trois routes, deux pages
frontend. Plus gros que "favoris"/"mes-réservations", plus petit qu'une vraie refonte.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Qui peut démarrer une conversation | N'importe qui sauf le propriétaire de l'objet | N'importe qui, y compris le propriétaire sur son propre objet | **A** — cohérent avec la règle déjà appliquée aux favoris. |
| Modification d'un message après envoi | Non, jamais | Oui, l'auteur peut le supprimer | **A** — cohérent avec la décision déjà prise pour les avis, garde l'historique intact. |
| Contenu d'un message | Validé : non vide, max 2000 caractères | Aucune limite | **A** — cohérent avec les contraintes déjà appliquées ailleurs dans le projet. |
| Granularité d'une conversation | Une conversation par (objet, autre utilisateur) | Une seule conversation par paire d'utilisateurs, tous objets confondus | **A** — garde le contexte "à propos de quel objet", plus simple à tracer. |

## 8. MVP et itérations suivantes

- **MVP** : US-14 (contacter), US-15 (poursuivre), US-16 (consulter mes conversations).
- **V2** : badge "non lu", notification.
- **Plus tard / backlog** : blocage, signalement, conversation multi-objets.

## 9. Questions ouvertes

- Aucune à ce stade.
