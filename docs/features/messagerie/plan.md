# Plan d'implémentation — messagerie

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes : US-14 (contacter), US-15 (poursuivre), US-16 (consulter mes
  conversations).
- Hors plan : badge "non lu", notification, blocage, signalement (voir section 5 de la fiche).

## 2. Décisions retenues

Reprise de la section 7 de la fiche (pas de message sur son propre objet, pas de modification
après envoi, contenu non vide et ≤ 2000 caractères, une conversation par (objet, autre
utilisateur)), plus décisions techniques prises en écrivant ce plan :

- **Deux tables** : `Conversation(id, item_id, initiateur_id, created_at)` avec
  `UNIQUE(item_id, initiateur_id)`, et `Message(id, conversation_id, auteur_id, contenu,
  created_at)`. Le "propriétaire" n'est pas stocké sur `Conversation` : il est toujours dérivé
  de `item.owner_id` au moment de la vérification d'accès (pas de duplication, pas de
  désynchronisation si l'objet change de propriétaire — cas qui n'existe pas aujourd'hui mais
  évite une donnée redondante).
- **`initiateur_id` est toujours l'autre personne que le propriétaire**, jamais le propriétaire
  lui-même : la contrainte `UNIQUE(item_id, initiateur_id)` garantit un seul fil par paire
  (objet, autre utilisateur), conforme à la décision de la fiche.
- **Participants autorisés à un fil** = `conversation.initiateur_id` et
  `conversation.item.owner_id`. Toute lecture/écriture vérifie
  `current_user.id in {initiateur_id, item.owner_id}`, sinon `AccesRefuse` (403). C'est la
  règle la plus sensible de cette feature (section 6.2 de la fiche) : testée explicitement par
  un tiers qui n'est ni l'un ni l'autre (AC-15.2).
- **Nouveau `MessagerieService`**, construit directement avec un nouveau
  `ConversationRepository` et `ItemRepository` (jamais `ItemService`), même motif que
  `FavoriService`/`AvisService`.
- **Pas de méthode nommée `list`** sur `ConversationRepository` (piège déjà rencontré) :
  `list_for_user(user_id)` pour la page "Mes messages".
- **`POST /items/{item_id}/messages`** crée la conversation si elle n'existe pas encore (via
  `get_by_item_and_initiateur`, puis `add` si absente), puis ajoute le message — une seule route
  couvre à la fois US-14 (première fois) et US-15 (fois suivantes), pas de distinction côté
  client entre "créer" et "répondre".
- **`GET /conversations`** liste mes conversations (comme initiateur OU comme propriétaire de
  l'objet concerné), toujours dérivées de `current_user.id`, jamais d'un paramètre client
  (point de sécurité explicite de la fiche, section 6.2).
- **`GET /conversations/{id}/messages`** lit le fil, avec la même vérification de participants.
- Migration chaînée après `bd47429381e5` (dernière révision existante, table `favoris`).

## 3. Étapes

### Étape 1 — Modèles `Conversation`/`Message` + migration

- **Objectif** : les deux tables, avec leurs contraintes.
- **Fichiers touchés** :
  - `backend/app/models/conversation.py` (nouveau)
  - `backend/app/models/message.py` (nouveau)
  - `backend/app/models/__init__.py`
  - `backend/alembic/versions/<nouvelle_revision>_conversations_messages.py` (nouveau)
- **Changements** :
  - `Conversation` : `id`, `item_id` (FK `items.id`, cascade), `initiateur_id` (FK `users.id`,
    cascade), `created_at` ; `UniqueConstraint('item_id', 'initiateur_id')`. Relations `item`,
    `initiateur` (sans `back_populates`, même motif que `Favori`).
  - `Message` : `id`, `conversation_id` (FK `conversations.id`, cascade), `auteur_id` (FK
    `users.id`, cascade), `contenu` (`Text`, `nullable=False`), `created_at`. Relation
    `conversation` (sans `back_populates`).
  - Pas de `CheckConstraint` sur la longueur du contenu en base (2000 caractères est une règle
    de présentation/API, validée par le schéma Pydantic à l'étape 3 — cohérent avec `Item.titre`
    dont la longueur max est aussi validée par schéma, pas par contrainte SQL).
- **Vérification** :
  ```bash
  docker compose build migrate backend
  docker compose run --rm migrate alembic upgrade head
  docker compose exec db psql -U gearshare -d gearshare -c "\d conversations"
  docker compose exec db psql -U gearshare -d gearshare -c "\d messages"
  docker compose run --rm migrate alembic downgrade -1
  docker compose run --rm migrate alembic upgrade head
  docker compose run --rm backend pytest -q
  ```

### Étape 2 — `ConversationRepository`/`MessageRepository`

- **Objectif** : accès aux deux tables.
- **Fichiers touchés** :
  - `backend/app/repositories/conversation.py` (nouveau)
  - `backend/tests/test_conversation_repository.py` (nouveau)
- **Changements** :
  - `ConversationRepository.get(conversation_id)`, `get_by_item_and_initiateur(item_id,
    initiateur_id)`, `add(conversation)`, `list_for_user(user_id)` (toutes les conversations où
    `initiateur_id == user_id` OU `item.owner_id == user_id`, jointure sur `Item`, eager
    loading `selectinload(Conversation.item).selectinload(Item.owner)` et
    `selectinload(Conversation.initiateur)`, triées par date du dernier message — ou, plus
    simple et suffisant pour ce MVP, par `Conversation.created_at.desc()`).
  - `ConversationRepository.add_message(message)` : ajoute un `Message` et le flush (même motif
    que les autres `add`). Pas de repository séparé pour `Message` : un seul repository
    couvre les deux tables, cohérent avec la taille réduite de la feature (une table dépend
    entièrement de l'autre, pas de cas d'usage de `Message` sans `Conversation`).
  - `ConversationRepository.list_messages(conversation_id)` : tous les messages d'une
    conversation, triés par `created_at.asc()`, avec `selectinload(Message.auteur)` (pour
    afficher le nom de l'auteur côté frontend sans requête supplémentaire).
- **Tests** : `test_get_by_item_et_initiateur_trouve_la_conversation_existante`,
  `test_get_by_item_et_initiateur_renvoie_none_si_absente`, `test_add_persiste_la_conversation`,
  `test_add_message_persiste_le_message`, `test_list_for_user_inclut_mes_conversations_comme_initiateur`,
  `test_list_for_user_inclut_mes_conversations_comme_proprietaire`,
  `test_list_for_user_exclut_les_conversations_ou_je_ne_suis_ni_l_un_ni_l_autre`,
  `test_list_messages_tries_par_date_ascendante`.
- **Vérification** :
  ```bash
  docker compose run --rm backend pytest -k test_conversation_repository -v
  ```

### Étape 3 — `MessagerieService`

- **Objectif** : les règles métier.
- **Fichiers touchés** :
  - `backend/app/services/messagerie.py` (nouveau)
  - `backend/tests/test_messagerie_service.py` (nouveau)
- **Changements** :
  - `envoyer_message(*, item_id, auteur_id, contenu) -> Message` :
    1. `item = self.items.get(item_id)` ; si `None` → `RessourceIntrouvable`.
    2. Si `item.owner_id == auteur_id` → `AccesRefuse` ("Vous ne pouvez pas vous envoyer un
       message sur votre propre materiel").
    3. `conversation = self.conversations.get_by_item_and_initiateur(item_id, auteur_id)` ; si
       `None`, la créer (`self.conversations.add(Conversation(item_id=item_id,
       initiateur_id=auteur_id))`).
    4. `self.conversations.add_message(Message(conversation_id=conversation.id,
       auteur_id=auteur_id, contenu=contenu))`.
    - Validation non vide / ≤ 2000 caractères : faite par le schéma Pydantic (`MessageCreate`,
      étape 4), pas par le service — cohérent avec "pas de HTTPException dans un service" et
      avec le principe déjà appliqué ailleurs (validation de forme = schéma, règle métier =
      service).
  - `repondre(*, conversation_id, auteur_id, contenu) -> Message` : utilisé quand on répond
    depuis la page de conversation (pas depuis la page de l'objet, où on ne connaît que
    `item_id`) :
    1. `conversation = self.conversations.get(conversation_id)` ; si `None` →
       `RessourceIntrouvable`.
    2. `self._verifier_participant(conversation, auteur_id)` (lève `AccesRefuse` si
       `auteur_id` n'est ni `conversation.initiateur_id` ni `conversation.item.owner_id`).
    3. `self.conversations.add_message(...)`.
  - `mes_conversations(*, user_id) -> list[Conversation]` : `self.conversations.list_for_user(user_id)`.
  - `messages_de(*, conversation_id, user_id) -> list[Message]` :
    1. `conversation = self.conversations.get(conversation_id)` ; si `None` →
       `RessourceIntrouvable`.
    2. `self._verifier_participant(conversation, user_id)`.
    3. `self.conversations.list_messages(conversation_id)`.
  - `_verifier_participant(conversation, user_id)` : méthode privée partagée par `repondre` et
    `messages_de`, pour ne pas dupliquer `user_id not in {conversation.initiateur_id,
    conversation.item.owner_id}` deux fois (nécessite que `conversation.item` soit chargé —
    `ConversationRepository.get` doit utiliser `selectinload(Conversation.item)`).
- **Tests** (`test_messagerie_service.py`) :
  - `test_envoyer_message_cree_la_conversation_au_premier_message`
  - `test_envoyer_message_reutilise_la_conversation_existante`
  - `test_envoyer_message_sur_son_propre_item_leve_acces_refuse`
  - `test_envoyer_message_item_inexistant_leve_ressource_introuvable`
  - `test_repondre_ajoute_un_message_a_la_conversation`
  - `test_repondre_tiers_sans_lien_leve_acces_refuse`
  - `test_repondre_conversation_absente_leve_ressource_introuvable`
  - `test_mes_conversations_isole_les_utilisateurs_sans_lien`
  - `test_messages_de_tiers_sans_lien_leve_acces_refuse`
- **Vérification** :
  ```bash
  docker compose run --rm backend pytest -k test_messagerie_service -v
  ```

### Étape 4 — API

- **Objectif** : exposer les routes.
- **Fichiers touchés** :
  - `backend/app/schemas/message.py` (nouveau)
  - `backend/app/api/deps.py`
  - `backend/app/routers/messagerie.py` (nouveau)
  - `backend/app/main.py`
  - `backend/tests/test_messagerie_api.py` (nouveau)
- **Changements** :
  - `schemas/message.py` :
    ```python
    class MessageCreate(BaseModel):
        model_config = ConfigDict(extra="forbid")
        contenu: str = Field(min_length=1, max_length=2000)

    class AuteurRead(BaseModel):
        model_config = ConfigDict(from_attributes=True)
        id: int
        display_name: str

    class MessageRead(BaseModel):
        model_config = ConfigDict(from_attributes=True)
        id: int
        auteur_id: int
        auteur: AuteurRead
        contenu: str
        created_at: datetime

    class ConversationRead(BaseModel):
        model_config = ConfigDict(from_attributes=True)
        id: int
        item_id: int
        item_titre: str
        autre_participant: AuteurRead
    ```
    `item_titre` et `autre_participant` sont calculés par le service (pas des colonnes), même
    motif que `ReservationMineRead.item_titre` dans la feature "mes-réservations" :
    `autre_participant` = l'initiateur si on consulte en tant que propriétaire, ou le
    propriétaire si on consulte en tant qu'initiateur — calculé dans
    `MessagerieService.mes_conversations` en comparant à `user_id`, puis attaché à l'objet
    `Conversation` avant sérialisation (attribut dynamique, comme `item_titre` sur
    `Reservation`).
  - `deps.py` : `get_messagerie_service` → `MessagerieService(ConversationRepository(db),
    ItemRepository(db))`, `MessagerieServiceDep`.
  - `routers/messagerie.py` :
    - `POST /items/{item_id}/messages` (`payload: MessageCreate`, `current_user: CurrentUser`,
      `service: MessagerieServiceDep`) → `response_model=MessageRead`, 201.
    - `GET /conversations` (`current_user`, `service`) → `response_model=list[ConversationRead]`.
    - `POST /conversations/{conversation_id}/messages` (`payload: MessageCreate`,
      `current_user`, `service`) → `response_model=MessageRead`, 201 (route "répondre").
    - `GET /conversations/{conversation_id}/messages` (`current_user`, `service`) →
      `response_model=list[MessageRead]`.
    - Pas de piège d'ordre de routes ici : aucune route `/conversations/{id}` à segment unique
      n'existe, tous les chemins ont un segment littéral supplémentaire après l'id
      (`/messages`), donc pas d'ambiguïté avec un éventuel futur `GET /conversations/{id}`.
  - `main.py` : `app.include_router(messagerie.router)`.
- **Tests** (`test_messagerie_api.py`), nommés `test_ac_14_*`/`test_ac_15_*`/`test_ac_16_*` :
  - `test_ac_14_1_envoyer_un_message_apparait_dans_la_conversation`
  - `test_ac_14_2_envoyer_sur_son_propre_item_renvoie_403`
  - `test_ac_14_3_envoyer_sans_etre_connecte_renvoie_401`
  - `test_ac_14_4_envoyer_sur_un_item_inexistant_renvoie_404`
  - `test_ac_14_5_message_vide_renvoie_422`
  - `test_ac_14_5_message_trop_long_renvoie_422`
  - `test_ac_15_1_repondre_ajoute_a_la_suite_de_la_conversation`
  - `test_ac_15_2_tiers_sans_lien_ne_peut_pas_lire_la_conversation`
  - `test_ac_15_2_tiers_sans_lien_ne_peut_pas_repondre`
  - `test_ac_16_1_mes_conversations_affiche_objet_et_interlocuteur`
  - `test_ac_16_2_sans_conversation_renvoie_liste_vide`
  - `test_ac_16_4_conversation_d_un_tiers_est_invisible`
  - `test_ac_16_3` (redirection anonyme) : couvert en recette manuelle (frontend), comme pour
    `AC-11.3`/`AC-06.3` dans les features précédentes.
- **Vérification** :
  ```bash
  docker compose run --rm backend pytest -q
  ```

### Étape 5 — Frontend

- **Objectif** : formulaire "Contacter le propriétaire" + page "Mes messages" + page de fil.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/messagerie.py` (nouveau)
  - `frontend/app/main.py`
  - `frontend/app/templates/items/detail.html`
  - `frontend/app/templates/messagerie/liste.html` (nouveau)
  - `frontend/app/templates/messagerie/conversation.html` (nouveau)
  - `frontend/app/templates/base.html`
- **Changements** :
  - `api_client.py` : `send_item_message(token, item_id, contenu)`,
    `list_conversations(token)`, `get_conversation_messages(token, conversation_id)`,
    `reply_conversation(token, conversation_id, contenu)`.
  - `routers/messagerie.py` :
    - `GET /messages` (page liste) → `templates/messagerie/liste.html`.
    - `GET /messages/{conversation_id}` (page fil) → `templates/messagerie/conversation.html`.
    - `POST /items/{item_id}/messages` (formulaire "Contacter le propriétaire" depuis
      `items/detail.html`) → redirige vers `/messages/{conversation_id}` (l'id est renvoyé par
      `MessageRead`... en pratique, `MessageCreate`/`MessageRead` n'exposent pas
      `conversation_id` : ajouter ce champ à `MessageRead` pour permettre cette redirection,
      ajustement à l'étape 4 si besoin pendant l'implémentation).
    - `POST /messages/{conversation_id}/repondre` (formulaire sur la page de fil) → redirige
      vers `/messages/{conversation_id}`.
  - `items/detail.html` : si `current_user and current_user.id != item.owner_id`, formulaire
    "Contacter le propriétaire" (textarea + bouton), même emplacement que le bouton favori.
  - `messagerie/liste.html` : table des conversations (objet, interlocuteur, lien vers le fil),
    ou "Vous n'avez aucune conversation pour le moment."
  - `messagerie/conversation.html` : historique des messages (auteur, contenu, date),
    formulaire de réponse en bas.
  - `base.html` : lien "Mes messages" dans `.nav-droite`, à côté de "Mes réservations"/"Mes
    favoris".
- **Tests** : aucun test automatisé (pas d'infra de test frontend dans ce projet, cohérent avec
  les features précédentes) ; couvert par la recette manuelle.
- **Vérification** :
  ```bash
  docker compose up -d --build
  curl ... (recette manuelle ci-dessous)
  ```

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-14.1 | `test_ac_14_1_envoyer_un_message_apparait_dans_la_conversation` | 4 |
| AC-14.2 | `test_ac_14_2_envoyer_sur_son_propre_item_renvoie_403` | 4 |
| AC-14.3 | `test_ac_14_3_envoyer_sans_etre_connecte_renvoie_401` | 4 |
| AC-14.4 | `test_ac_14_4_envoyer_sur_un_item_inexistant_renvoie_404` | 4 |
| AC-14.5 | `test_ac_14_5_message_vide_renvoie_422` / `test_ac_14_5_message_trop_long_renvoie_422` | 4 |
| AC-15.1 | `test_ac_15_1_repondre_ajoute_a_la_suite_de_la_conversation` | 4 |
| AC-15.2 | `test_ac_15_2_tiers_sans_lien_ne_peut_pas_lire_la_conversation` / `..._repondre` | 4 |
| AC-16.1 | `test_ac_16_1_mes_conversations_affiche_objet_et_interlocuteur` | 4 |
| AC-16.2 | `test_ac_16_2_sans_conversation_renvoie_liste_vide` | 4 |
| AC-16.3 | recette manuelle | 5 |
| AC-16.4 | `test_ac_16_4_conversation_d_un_tiers_est_invisible` | 4 |

## 5. Migration et retour arrière

- Réversible : `downgrade()` fait `op.drop_table('messages')` puis `op.drop_table('conversations')`
  (ordre inverse de la création, `messages` dépend de `conversations`).
- Revert = revert des commits des étapes 1-5 + `alembic downgrade` de deux révisions si la
  migration a déjà été jouée.

## 6. Recette manuelle

1. Se connecter en tant que bob. Visiter un objet d'alice : le formulaire "Contacter le
   propriétaire" est visible. Envoyer un message : redirection vers la page de la conversation,
   le message apparaît.
2. Visiter `/messages` côté bob : la conversation apparaît avec le titre de l'objet et "Alice".
3. Répondre depuis la page de la conversation : le nouveau message s'ajoute à la suite.
4. Se connecter en tant qu'alice, visiter `/messages` : la même conversation apparaît, avec
   "Bob" comme interlocuteur. Répondre : le message s'ajoute, visible ensuite côté bob.
5. Visiter la page de détail de son propre objet (côté alice) : aucun formulaire de contact.
6. Se connecter en tant que carol (sans lien avec cette conversation) : `/messages` ne montre
   pas la conversation entre bob et alice.
7. Se déconnecter et tenter de visiter `/messages` : redirection vers `/connexion` (AC-16.3).
8. Envoyer un message vide ou très long depuis le formulaire : erreur affichée, pas de
   plantage.
