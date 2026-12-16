# Plan d'implémentation — avis

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 (clôturer un prêt), US-02 (laisser un avis),
  US-03 (voir la réputation d'un objet).
- Hors plan (renvoyé à une itération suivante ou au backlog) : avis croisé (noter
  l'emprunteur), modification/suppression d'un avis, modération, notifications, tri des
  objets par note, clôture automatique à date de fin.

## 2. Décisions retenues

Reprise de la section 7 de la fiche (propriétaire seul peut clôturer, emprunteur seul peut
noter, avis figé, moyenne calculée à la lecture, "Pas encore d'avis" si aucun avis), plus
décisions techniques prises en écrivant ce plan :

- **Clôture = route dédiée, séparée de l'annulation.** `POST /reservations/{id}/cloturer`,
  sans corps de requête (aucune donnée à envoyer), `response_model=ReservationRead`. Chaque
  route a un seul sens et ses propres règles d'autorisation : `PATCH /reservations/{id}` reste
  réservé à l'annulation (emprunteur OU propriétaire), la nouvelle route est réservée à la
  clôture (propriétaire seul). Le schéma `ReservationCancel` existant n'est pas modifié.
- **Aucune migration n'est nécessaire pour la clôture.** `statut` accepte déjà `'terminee'`
  dans la `CheckConstraint` du modèle `Reservation` et dans la migration initiale — ce
  prérequis est un manque de code métier/API, pas de schéma.
- **Libération du créneau à la clôture : automatique, sans code supplémentaire.**
  `ReservationRepository.find_chevauchements()` ne considère que les réservations `statut ==
  "active"` : dès qu'une réservation passe à `"terminee"` (ou `"annulee"`), son créneau est de
  nouveau réservable immédiatement. Cela répond à la première question ouverte de la fiche
  (pas de délai de grâce) sans développement dédié.
- **Table `avis`** : `id`, `reservation_id` (FK vers `reservations.id`, `ondelete="CASCADE"`,
  `UNIQUE` — nommée `avis_reservation_id_unique`), `note` (`SmallInteger`, `CHECK (note BETWEEN
  1 AND 5)` nommée `avis_note_valide`), `commentaire` (`Text`, nullable, limite applicative
  1000 caractères comme pour `Item.description`), `created_at` (`DateTime(timezone=True)`,
  `server_default=func.now()`).
- **Nouveau service `AvisService`**, nouveau repository `AvisRepository`, nouveaux schémas
  `AvisCreate`/`AvisRead` — même structure que `ReservationService`/`ReservationRepository`.
  La route `POST /reservations/{id}/avis` est ajoutée au router `reservations.py` existant
  (ressource imbriquée sous réservation, comme la fiche le propose).
- **Moyenne et nombre d'avis calculés à la lecture** (option A de la fiche) via
  `AvisRepository.stats_for_item(item_id)` : une requête agrégée (`AVG`/`COUNT`) jointe
  `avis` → `reservations` filtrée sur `item_id`, qui renvoie `(None, 0)` si aucun avis, sinon
  `(moyenne arrondie à 1 décimale, nombre)`.
- **`ItemService.get()` et `.list()` attachent `note_moyenne`/`nombre_avis` à chaque instance
  `Item` renvoyée** (attributs Python simples, non mappés, posés avant le `return`, jamais
  flushés en base) plutôt que de construire un objet de réponse ad hoc dans le router. Le
  router reste inchangé (`return service.get(id)` / `return service.list(...)`), et
  `ItemRead` (déjà `from_attributes=True`) lit ces attributs comme n'importe quel autre.
  `ItemService` prend donc désormais `AvisRepository` en plus de `ItemRepository` dans son
  constructeur ; `deps.get_item_service` est mis à jour en conséquence.
- **Portée de la réputation : visible aussi dans la liste des objets.** `ItemRead` est
  enrichi (pas de schéma séparé pour le détail) : `note_moyenne`/`nombre_avis` apparaissent
  à la fois sur `GET /items/{id}` et `GET /items`. Décision tranchée par l'utilisateur : la
  fiche exclut le *tri/filtre* par note dans la liste (section 5), pas le simple affichage.
- **Frontend** : le frontend ne décode pas le JWT lui-même. Pour savoir si l'utilisateur
  courant est propriétaire de l'objet ou emprunteur de la réservation (afficher le bon
  bouton/formulaire), `ApiClient` gagne une méthode `get_current_user(token)` qui appelle
  `GET /auth/me` (route déjà existante côté backend) ; les routers frontend comparent
  `current_user["id"]` à `item["owner_id"]` / `reservation["borrower_id"]`.

## 3. Étapes

### Étape 1 — Clôturer une réservation (prérequis bloquant)

- **Objectif** : permettre au propriétaire d'un objet de faire passer une réservation active
  à `"terminee"`, sans aucune migration (le statut existe déjà en base).
- **Fichiers touchés** :
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_cloture_reservation.py` (nouveau)
- **Changements** :
  - Ajouter `ReservationService.cloturer(reservation_id, *, current_user_id) -> Reservation` :
    récupère la réservation via `self.get()` (404 si absente), vérifie
    `item.owner_id == current_user_id` (sinon `AccesRefuse`), vérifie `statut == "active"`
    (sinon `ConflitMetier`), passe `statut` à `"terminee"`.
  - Ajouter la route `POST /reservations/{reservation_id}/cloturer`,
    `response_model=ReservationRead`, sans corps de requête, qui appelle
    `service.cloturer(reservation_id, current_user_id=current_user.id)`. Le schéma
    `ReservationCancel` et la route `PATCH /reservations/{id}` existante ne changent pas.
- **Tests à écrire** :
  - `test_ac_01_1_cloture_passe_terminee` : propriétaire clôture une réservation active → 200,
    `statut == "terminee"`.
  - `test_ac_01_2_cloture_refusee_si_pas_proprietaire` : emprunteur et tiers tentent de
    clôturer → 403 chacun.
  - `test_ac_01_3_cloture_refusee_si_deja_terminee_ou_annulee` : deux cas (déjà `terminee`,
    déjà `annulee`) → 409.
  - `test_ac_01_4_cloture_anonyme_refusee` : requête sans jeton → 401.
  - `test_ac_01_5_cloture_reservation_inexistante` : id inexistant → 404.
- **Critères d'acceptation couverts** : AC-01.1, AC-01.2, AC-01.3, AC-01.4, AC-01.5.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k test_cloture_reservation
  ```

### Étape 2 — Table `avis` (migration, modèle, repository)

- **Objectif** : poser la base de données et l'accès brut de la future fonctionnalité d'avis,
  sans aucune règle métier.
- **Fichiers touchés** :
  - `backend/app/models/avis.py` (nouveau)
  - `backend/app/models/reservation.py` (relation `avis` optionnelle vers `Avis`, pour
    cohérence avec les autres relations du modèle)
  - `backend/app/repositories/avis.py` (nouveau)
  - `backend/alembic/versions/<revision>_avis_table.py` (nouveau)
  - `backend/tests/test_avis_modele.py` (nouveau)
- **Changements** :
  - Modèle `Avis` : colonnes et contraintes décrites en section 2.
  - `AvisRepository.get(id)`, `.get_by_reservation(reservation_id) -> Avis | None`,
    `.add(avis) -> Avis` (même forme que `ReservationRepository`), `.stats_for_item(item_id) ->
    tuple[float | None, int]`.
  - Migration Alembic créée via `alembic revision --autogenerate`, relue et nommée à la main
    (contraintes nommées comme le reste du projet).
- **Tests à écrire** :
  - `test_avis_reservation_id_unique` : deux avis sur la même réservation → erreur
    d'intégrité SQL (`UNIQUE`).
  - `test_avis_note_hors_intervalle_rejetee_en_base` : insertion directe avec `note=0` ou
    `note=6` → erreur d'intégrité SQL (`CHECK`).
- **Critères d'acceptation couverts** : aucun directement (étape de base pour US-02/US-03).
- **Vérification** :

  ```bash
  docker compose exec backend alembic upgrade head
  docker compose run --rm backend pytest -k test_avis_modele
  ```

### Étape 3 — Règles métier de l'avis (`AvisService`)

- **Objectif** : encoder les règles d'US-02 indépendamment de HTTP (auteur = emprunteur,
  réservation terminée, unicité).
- **Fichiers touchés** :
  - `backend/app/services/avis.py` (nouveau)
  - `backend/tests/test_avis_service.py` (nouveau)
- **Changements** :
  - `AvisService(avis: AvisRepository, reservations: ReservationRepository)`.
  - `creer(reservation_id, *, auteur_id, note, commentaire) -> Avis` : récupère la réservation
    (404 si absente) ; si `reservation.borrower_id != auteur_id` → `AccesRefuse` ; si
    `reservation.statut != "terminee"` → `ConflitMetier` ; si un avis existe déjà pour cette
    réservation → `ConflitMetier` ; sinon crée et renvoie l'avis.
- **Tests à écrire** :
  - `test_avis_service_cree_avis_sur_reservation_terminee`
  - `test_avis_service_refuse_second_avis_meme_reservation`
  - `test_avis_service_refuse_si_auteur_nest_pas_emprunteur`
  - `test_avis_service_refuse_si_reservation_pas_terminee`
  - `test_avis_service_leve_ressource_introuvable_si_reservation_inexistante`
- **Critères d'acceptation couverts** : aucun directement (couverture dupliquée au niveau
  service ; la couverture officielle des AC se fait à l'étape 4, au niveau API).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k test_avis_service
  ```

### Étape 4 — Route `POST /reservations/{id}/avis`

- **Objectif** : exposer la création d'avis en HTTP, avec authentification et validation.
- **Fichiers touchés** :
  - `backend/app/schemas/avis.py` (nouveau)
  - `backend/app/api/deps.py` (`get_avis_service` + `AvisServiceDep`)
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_avis_api.py` (nouveau)
- **Changements** :
  - `AvisCreate(note: int = Field(ge=1, le=5), commentaire: str | None = Field(default=None,
    max_length=1000))`, `model_config = ConfigDict(extra="forbid")`.
  - `AvisRead(id, reservation_id, note, commentaire, created_at)`,
    `ConfigDict(from_attributes=True)`.
  - `get_avis_service(db) -> AvisService(AvisRepository(db), ReservationRepository(db))`.
  - Route `POST /reservations/{reservation_id}/avis`, `response_model=AvisRead`,
    `status_code=201`, protégée par la dépendance déjà posée sur tout le router
    (`dependencies=[Depends(get_current_user)]`) → couvre AC-02.6 sans code supplémentaire ;
    la validation Pydantic de `note` couvre AC-02.5 sans code supplémentaire.
- **Tests à écrire** :
  - `test_ac_02_1_avis_cree_sur_reservation_terminee` : emprunteur, réservation `terminee`,
    pas d'avis existant → 201, avis lié à la réservation.
  - `test_ac_02_2_avis_double_refuse` : second avis sur la même réservation → 409.
  - `test_ac_02_3_avis_refuse_si_pas_emprunteur` : propriétaire et tiers tentent de noter →
    403 chacun.
  - `test_ac_02_4_avis_refuse_si_pret_non_termine` : réservation `active` puis `annulee` →
    409 dans les deux cas.
  - `test_ac_02_5_avis_note_hors_intervalle_rejetee` : `note=0` et `note=6` → 422 chacun.
  - `test_ac_02_6_avis_anonyme_refuse` : sans jeton → 401.
  - `test_ac_02_7_avis_reservation_inexistante` : id inexistant → 404.
- **Critères d'acceptation couverts** : AC-02.1, AC-02.2, AC-02.3, AC-02.4, AC-02.5, AC-02.6,
  AC-02.7.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k test_avis_api
  ```

### Étape 5 — Réputation d'un objet

- **Objectif** : afficher la moyenne et le nombre d'avis sur `GET /items/{id}` et `GET /items`
  (schéma de sortie partagé, décision du 2026-12-16 : réputation visible aussi dans la liste).
- **Fichiers touchés** :
  - `backend/app/schemas/item.py`
  - `backend/app/services/item.py`
  - `backend/app/api/deps.py` (`get_item_service` mis à jour)
  - `backend/tests/test_reputation_item.py` (nouveau)
  - `backend/tests/test_authorization.py` (effet de bord non anticipé par ce plan : le
    changement de signature de `ItemService.__init__` cassait un appel direct
    `ItemService(ItemRepository(db))` existant dans ce fichier, corrigé en y ajoutant
    `AvisRepository(db)` — relevé par le relecteur, ajouté ici après coup pour que la
    trace reste honnête)
- **Changements** :
  - `ItemRead` gagne `note_moyenne: float | None` et `nombre_avis: int`.
  - `ItemService.__init__(self, items: ItemRepository, avis: AvisRepository)`.
  - `ItemService.get()` et `.list()` appellent `self.avis.stats_for_item(item.id)` pour chaque
    item renvoyé et posent `item.note_moyenne`, `item.nombre_avis` avant de le retourner.
  - `get_item_service(db) -> ItemService(ItemRepository(db), AvisRepository(db))`.
- **Tests à écrire** :
  - `test_ac_03_1_moyenne_et_nombre_avis_affiches` : objet avec plusieurs avis → `note_moyenne`
    arrondie à une décimale, `nombre_avis` correct dans la réponse de `GET /items/{id}` (et
    dans `GET /items`).
  - `test_ac_03_2_pas_encore_davis` : objet sans avis → `note_moyenne is None`,
    `nombre_avis == 0`.
- **Critères d'acceptation couverts** : AC-03.1, AC-03.2.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k test_reputation_item
  ```

### Étape 6 — Frontend

- **Objectif** : bouton de clôture côté propriétaire, formulaire d'avis côté emprunteur,
  affichage de la réputation sur la page objet (et dans la liste).
- **Fichiers touchés** :
  - `frontend/app/api_client.py` (`get_current_user`, `close_reservation`, `create_avis`)
  - `frontend/app/routers/reservations.py` (route de clôture ; adaptation de
    `annuler_reservation` si le payload `statut` est maintenant partagé)
  - `frontend/app/routers/items.py` (passer `current_user` et les stats de réputation au
    template)
  - `frontend/app/templates/items/detail.html`
  - `frontend/app/templates/items/liste.html` (ou équivalent, pour afficher la réputation dans
    la liste)
- **Changements** :
  - `item_detail_page` appelle `api_client.get_current_user(token)` (si connecté) et calcule
    `est_proprietaire = current_user and current_user["id"] == item["owner_id"]`, et par
    réservation `est_mon_emprunt = current_user and reservation["borrower_id"] ==
    current_user["id"]`.
  - Dans `items/detail.html`, pour chaque réservation `"active"` dont l'utilisateur est
    propriétaire : bouton "Clôturer" (`POST /reservations/{id}/cloturer`) à côté du bouton
    "Annuler" existant.
  - Pour chaque réservation `"terminee"` dont l'utilisateur est l'emprunteur et qui n'a pas
    encore d'avis : formulaire note (1-5) + commentaire optionnel, `POST
    /reservations/{id}/avis`.
  - En haut de `items/detail.html`, et dans chaque carte de la liste : affichage de
    `item.note_moyenne`/`item.nombre_avis`, ou "Pas encore d'avis" si `note_moyenne is None`.
- **Tests à écrire** : aucun test automatisé (pas de framework de test frontend dans ce
  dépôt) ; vérification par la recette manuelle (section 6).
- **Critères d'acceptation couverts** : aucun AC supplémentaire au-delà de ceux déjà couverts
  côté API ; cette étape rend le comportement accessible dans l'interface.
- **Vérification** : recette manuelle (section 6) + `docker compose up -d` puis parcours dans
  le navigateur.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_cloture_passe_terminee` | 1 |
| AC-01.2 | `test_ac_01_2_cloture_refusee_si_pas_proprietaire` | 1 |
| AC-01.3 | `test_ac_01_3_cloture_refusee_si_deja_terminee_ou_annulee` | 1 |
| AC-01.4 | `test_ac_01_4_cloture_anonyme_refusee` | 1 |
| AC-01.5 | `test_ac_01_5_cloture_reservation_inexistante` | 1 |
| AC-02.1 | `test_ac_02_1_avis_cree_sur_reservation_terminee` | 4 |
| AC-02.2 | `test_ac_02_2_avis_double_refuse` | 4 |
| AC-02.3 | `test_ac_02_3_avis_refuse_si_pas_emprunteur` | 4 |
| AC-02.4 | `test_ac_02_4_avis_refuse_si_pret_non_termine` | 4 |
| AC-02.5 | `test_ac_02_5_avis_note_hors_intervalle_rejetee` | 4 |
| AC-02.6 | `test_ac_02_6_avis_anonyme_refuse` | 4 |
| AC-02.7 | `test_ac_02_7_avis_reservation_inexistante` | 4 |
| AC-03.1 | `test_ac_03_1_moyenne_et_nombre_avis_affiches` | 5 |
| AC-03.2 | `test_ac_03_2_pas_encore_davis` | 5 |

## 5. Migration et retour arrière

- La migration de l'étape 2 (création de la table `avis`) est réversible : `downgrade()` fait
  `op.drop_table('avis')` — aucune donnée n'est perdue ailleurs puisqu'aucune autre table n'est
  touchée.
- Aucune migration n'est nécessaire pour la clôture (étape 1) : le statut `'terminee'` est déjà
  autorisé par la `CheckConstraint` existante depuis la migration initiale.
- Aucune donnée existante n'est affectée : aucune réservation n'est aujourd'hui `terminee`
  (le statut n'est jamais écrit par le code actuel), donc la migration ne traite aucune donnée
  historique.
- Si la feature doit être retirée après livraison : revert des commits des étapes 6 → 1 dans
  l'ordre inverse, puis `alembic downgrade -1` pour retirer la table `avis`. Le statut
  `'terminee'` reste inoffensif même sans la feature (rien ne le lit plus si la route de
  clôture est retirée), donc le retour arrière est sans effet de bord sur les réservations
  existantes.

## 6. Recette manuelle

1. Se connecter en tant que propriétaire d'un objet ayant une réservation active (créée par un
   autre compte). Sur la page de l'objet, cliquer "Clôturer" → la réservation passe à
   "terminee".
2. Se reconnecter en tant que tiers (ni propriétaire ni emprunteur) sur une autre réservation
   active du même objet : vérifier qu'aucun bouton "Clôturer" ne s'affiche, et que l'appel
   direct à l'API renvoie 403.
3. Se connecter en tant qu'emprunteur de la réservation clôturée : un formulaire d'avis
   apparaît (note + commentaire optionnel). Soumettre une note de 4 avec un commentaire →
   l'avis est créé, le formulaire disparaît pour cette réservation.
4. Retenter de laisser un avis sur la même réservation (en rejouant l'appel API) → 409.
5. Consulter la page de l'objet, et la liste des objets, sans être connecté : la note moyenne
   et le nombre d'avis sont visibles aux deux endroits.
6. Consulter la page d'un objet n'ayant encore aucun avis : "Pas encore d'avis" s'affiche, pas
   de note.
7. Tenter de laisser un avis sur une réservation encore "active" (via l'API, en l'absence de
   formulaire pour ce cas dans l'UI) → 409.
