# Plan d'implémentation — notation-emprunteur

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-04 (noter l'emprunteur), US-05 (voir la réputation
  d'un emprunteur). C'est le MVP complet de la V2 (section 8 de la fiche).
- Hors plan (backlog, section 8 de la fiche) : seuil métier bloquant une réservation sur mauvaise
  réputation ; notifications à la publication d'un avis sur l'emprunteur.
- Hors plan (hors périmètre, section 5 de la fiche) : modification/suppression d'un avis,
  modération, tri/filtre des emprunteurs par note, page emprunteur dédiée.

## 2. Décisions retenues

Reprise de la section 7 de la fiche (réputation emprunteur visible par tout authentifié ;
affichage dans la liste des réservations de la page objet, pas de nouvelle page ; `role` en
colonne texte + `CheckConstraint`, pas d'ENUM Postgres), plus décisions techniques prises en
écrivant ce plan :

- **Un seul endpoint, rôle déduit du jeton, jamais du corps.** `POST /reservations/{id}/avis`
  ne change pas de signature côté client (`AvisCreate` reste `note` + `commentaire`). Dans
  `AvisService.creer()`, le rôle de l'avis créé est déterminé en comparant `auteur_id` (tiré du
  jeton, jamais du corps) à `item.owner_id` d'une part et `reservation.borrower_id` d'autre
  part :
  - `auteur_id == item.owner_id` → `role = "proprietaire"` (il note l'emprunteur) ;
  - sinon `auteur_id == reservation.borrower_id` → `role = "emprunteur"` (il note le prêt, comme
    en V1) ;
  - sinon → `AccesRefuse` (403).
  `AvisService` reçoit donc en plus un `ItemRepository` dans son constructeur (pour résoudre
  `item.owner_id` depuis `reservation.item_id`), au même titre que `ReservationRepository`.
- **Cas limite connu et volontairement non traité : auto-réservation.** Rien n'empêche
  aujourd'hui un utilisateur de réserver son propre objet. Avec la règle ci-dessus (propriétaire
  vérifié avant emprunteur), cette personne serait toujours traitée comme "propriétaire",
  jamais comme "emprunteur". Décision explicite : on l'ignore pour cette V2 (hors périmètre,
  l'auto-réservation elle-même n'est déjà pas empêchée par le code existant), à revisiter plus
  tard si besoin dans une feature séparée.
- **Ordre des vérifications dans `AvisService.creer()`** (identique à l'ordre V1, le rôle
  s'insère avant la vérification de doublon) : réservation introuvable → 404 ; rôle non
  déterminable (ni propriétaire ni emprunteur) → 403 ; réservation pas `terminee` → 409 ; avis
  déjà existant pour ce `(reservation_id, role)` → 409 ; sinon création. Cet ordre couvre à la
  fois les AC-04.* (côté propriétaire) et les AC-02.* déjà livrés (côté emprunteur, inchangés en
  comportement observable).
- **`AvisRepository.get_by_reservation(reservation_id)` devient
  `get_by_reservation_and_role(reservation_id, role)`**, cohérent avec la nouvelle contrainte
  `UNIQUE(reservation_id, role)`. Seul `AvisService.creer()` l'appelle ; pas d'autre
  utilisation à migrer.
- **`AvisRepository.stats_for_item(item_id)` est corrigée pour filtrer `role == 'emprunteur'`
  explicitement** (`.where(Reservation.item_id == item_id, Avis.role == "emprunteur")`). Avant
  l'ajout de la colonne `role`, tous les avis en base étaient implicitement des avis
  "emprunteur" (seul cas possible en V1), donc cette méthode fonctionnait par accident ; dès
  que des avis `role='proprietaire'` existeront, ne pas filtrer mélangerait les deux
  réputations — interdit explicitement par la fiche (section 5). Ce correctif est posé dans la
  même étape que l'ajout de la colonne `role`, pour qu'il n'existe jamais d'état intermédiaire
  où la réputation d'objet est fausse.
- **Nouvelle méthode symétrique `AvisRepository.stats_for_emprunteur(user_id) -> tuple[float |
  None, int]`** : même requête agrégée que `stats_for_item`, mais jointe sur
  `Reservation.borrower_id == user_id` et filtrée sur `Avis.role == "proprietaire"`.
- **Exposition HTTP de la réputation emprunteur : champs ajoutés à `ReservationRead`**, pas de
  route `/users/{id}/reputation` dédiée. Raison : la fiche tranche déjà (section 7, option B)
  que l'affichage se fait "dans la liste des réservations sur la page de l'objet" — une route
  `/users/{id}` séparée demanderait une page ou un appel frontend supplémentaire pour un
  affichage qui n'existe que dans ce contexte précis. `ReservationRead` gagne
  `emprunteur_note_moyenne: float | None` et `emprunteur_nombre_avis: int`, peuplés par
  `ReservationService.get()`/`.list()` exactement sur le modèle de
  `ItemService._avec_reputation()` (attributs Python posés sur l'instance ORM avant retour,
  jamais flushés). `ReservationService` reçoit donc en plus un `AvisRepository` dans son
  constructeur. Comme `GET /reservations` est déjà sous l'authentification obligatoire du
  router (`dependencies=[Depends(get_current_user)]`), le fait que la réputation soit "visible
  par tout authentifié" (décision de la fiche) est déjà satisfait sans vérification
  supplémentaire — il n'y a pas besoin de restreindre l'accès au propriétaire de l'objet.
- **Relation `Reservation.avis` : passage de un-à-un à un-à-plusieurs.** En V1,
  `Reservation.avis` est `uselist=False` (un seul avis par réservation). Avec deux rôles
  possibles, une réservation `terminee` peut avoir jusqu'à deux lignes `avis` (une
  `emprunteur`, une `proprietaire`). La relation devient `Mapped[list["Avis"]]` sans
  `uselist=False`. Vérifié qu'aucun code ne lit `reservation.avis` comme un objet singulier
  (seule la définition de la relation la mentionne) : changement sans impact ailleurs.
- **Frontend : aucun changement dans `api_client.py` ni dans
  `frontend/app/routers/reservations.py`/`items.py`.** `create_avis()` ne prend toujours que
  `note`/`commentaire` (le rôle est déduit côté backend) ; `laisser_avis()` (route frontend
  existante `POST /reservations/{id}/avis`) est déjà générique et sert aux deux formulaires
  (même action, même gestion d'erreur 409/422). `item_detail_page` passe déjà `current_user`
  au template. Seul `items/detail.html` change : un second formulaire "Noter l'emprunteur"
  (symétrique du formulaire "Laisser un avis"), affiché au propriétaire de l'objet pour chaque
  réservation `terminee`, et l'affichage de `emprunteur_note_moyenne`/`emprunteur_nombre_avis`
  (ou "Pas encore d'avis") à côté de chaque ligne de réservation dans le tableau existant.

## 3. Étapes

### Étape 1 — Migration, modèle, repository

- **Objectif** : faire évoluer la table `avis` existante (colonne `role`, nouvelle contrainte
  d'unicité) sans perte de données, et adapter le modèle/repository en conséquence — y compris
  le correctif de `stats_for_item` pour qu'il n'existe jamais d'état où il mélange les rôles.
- **Fichiers touchés** :
  - `backend/alembic/versions/<nouvelle_revision>_avis_role.py` (nouveau, `down_revision =
    '259d866e1b45'`)
  - `backend/app/models/avis.py`
  - `backend/app/models/reservation.py` (relation `avis`)
  - `backend/app/repositories/avis.py`
  - `backend/tests/test_avis_modele.py` (mis à jour : les `Avis(...)` construits directement en
    base doivent désormais fournir `role=`, sinon ils violeront `NOT NULL`)
  - `backend/tests/test_reputation_item.py` (aucun changement de comportement attendu, mais à
    rejouer en premier pour confirmer la non-régression du correctif `stats_for_item`)
- **Changements** :
  - Modèle `Avis` : nouvelle colonne `role: Mapped[str] = mapped_column(String(20),
    nullable=False)` ; `__table_args__` remplace `UniqueConstraint("reservation_id", ...)` par
    `UniqueConstraint("reservation_id", "role", name="avis_reservation_id_role_unique")` et
    ajoute `CheckConstraint("role IN ('emprunteur', 'proprietaire')", name="avis_role_valide")`.
  - `Reservation.avis` devient `Mapped[list["Avis"]]` (retrait de `uselist=False`), cascade
    inchangée.
  - `AvisRepository.get_by_reservation(reservation_id)` renommé
    `get_by_reservation_and_role(reservation_id, role)`, filtre ajouté sur `Avis.role`.
  - `AvisRepository.stats_for_item(item_id)` : ajout de `Avis.role == "emprunteur"` au `WHERE`.
  - `AvisRepository.stats_for_emprunteur(user_id)` (nouveau) : même forme que
    `stats_for_item`, jointe sur `Reservation.borrower_id == user_id`, filtrée sur
    `Avis.role == "proprietaire"`.
  - **Migration** (détail en section 5, à relire attentivement avant d'exécuter en séance) :
    1. `op.add_column('avis', sa.Column('role', sa.String(20), nullable=True))` (nullable
       d'abord, pour pouvoir peupler les lignes existantes sans les bloquer).
    2. `op.execute("UPDATE avis SET role = 'emprunteur' WHERE role IS NULL")` — backfill des
       vraies lignes présentes en base (celles créées en séance 6, pas des fixtures de test).
       Avant d'exécuter en dev/prod : `SELECT count(*) FROM avis WHERE role IS NULL` pour
       confirmer le nombre de lignes concernées (à noter dans la recette, section 6).
    3. `op.alter_column('avis', 'role', nullable=False)`.
    4. `op.drop_constraint('avis_reservation_id_unique', 'avis', type_='unique')`.
    5. `op.create_unique_constraint('avis_reservation_id_role_unique', 'avis',
       ['reservation_id', 'role'])`.
    6. `op.create_check_constraint('avis_role_valide', 'avis', "role IN ('emprunteur',
       'proprietaire')")`.
    `downgrade()` : voir section 5 — n'est **pas** une simple inversion ligne à ligne de
    `upgrade()`, car elle est structurellement impossible à rendre non destructive si des avis
    `role='proprietaire'` ont été créés entre-temps.
- **Tests à écrire/adapter** :
  - `test_avis_modele.py` : ajouter `role="emprunteur"` aux deux tests existants
    (`test_avis_reservation_id_unique`, `test_avis_note_hors_intervalle_rejetee_en_base`) pour
    qu'ils continuent de passer sous la contrainte `NOT NULL`.
  - `test_avis_role_valide_rejetee_en_base` (nouveau) : insertion directe avec `role="autre"` →
    `IntegrityError` (contrainte `avis_role_valide`).
  - `test_avis_reservation_id_unique_par_role` (nouveau) : deux avis `role="emprunteur"` sur la
    même réservation → `IntegrityError` ; un avis `role="emprunteur"` et un avis
    `role="proprietaire"` sur la **même** réservation → autorisé (pas d'erreur), confirmant que
    la contrainte porte bien sur le couple et pas seulement sur `reservation_id`.
  - Rejouer `test_reputation_item.py` tel quel (aucune modification de ce fichier) pour
    confirmer que le filtre ajouté à `stats_for_item` ne change rien au comportement observé en
    V1 (aucun avis `proprietaire` n'existe encore à ce stade du plan).
- **Critères d'acceptation couverts** : aucun directement (étape de base pour US-04/US-05).
- **Vérification** :

  ```bash
  docker compose exec backend alembic upgrade head
  docker compose run --rm backend pytest -k "test_avis_modele or test_reputation_item"
  ```

### Étape 2 — Règles métier : `AvisService.creer()` déduit le rôle

- **Objectif** : encoder la déduction du rôle depuis le jeton et les deux sens de vérification
  d'autorisation (propriétaire note l'emprunteur / emprunteur note le prêt), indépendamment de
  HTTP.
- **Fichiers touchés** :
  - `backend/app/services/avis.py`
  - `backend/tests/test_avis_service.py` (le helper `_avis_service(db)` doit désormais
    construire `AvisService(AvisRepository(db), ReservationRepository(db),
    ItemRepository(db))`)
- **Changements** :
  - `AvisService.__init__(self, avis: AvisRepository, reservations: ReservationRepository,
    items: ItemRepository)`.
  - `creer(reservation_id, *, auteur_id, note, commentaire)` : logique décrite en section 2
    (déduction du rôle avant la vérification de doublon, ordre des erreurs inchangé sinon).
- **Tests à écrire** (en plus des tests V1 existants, qui doivent continuer à passer sans
  modification de leur code — seul le helper change) :
  - `test_avis_service_proprietaire_note_emprunteur_cree_avis_role_proprietaire` : propriétaire
    note sur une réservation `terminee` → avis créé avec `role == "proprietaire"`.
  - `test_avis_service_refuse_second_avis_proprietaire_meme_reservation` : propriétaire note
    deux fois → `ConflitMetier` à la deuxième tentative (le premier avis `emprunteur` déjà
    existant, s'il y en a un, ne doit pas bloquer celui du propriétaire, et réciproquement).
  - `test_avis_service_emprunteur_et_proprietaire_peuvent_tous_deux_noter_la_meme_reservation` :
    sur une même réservation `terminee`, l'emprunteur note (role `emprunteur`) puis le
    propriétaire note (role `proprietaire`) → les deux créations réussissent.
  - `test_avis_service_refuse_si_auteur_ni_proprietaire_ni_emprunteur` : un tiers tente de noter
    → `AccesRefuse`.
- **Critères d'acceptation couverts** : aucun directement (couverture dupliquée au niveau
  service ; couverture officielle à l'étape 3).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k test_avis_service
  ```

### Étape 3 — API : `POST /reservations/{id}/avis` expose le double rôle

- **Objectif** : vérifier bout en bout, via l'API déjà existante, que le propriétaire peut
  désormais noter l'emprunteur, avec les mêmes codes HTTP que pour l'avis emprunteur (AC-04.1
  à AC-04.7).
- **Fichiers touchés** :
  - `backend/app/schemas/avis.py` (`AvisRead` gagne `role: str`)
  - `backend/app/api/deps.py` (`get_avis_service` passe désormais `ItemRepository(db)` en plus)
  - `backend/tests/test_avis_api.py`
- **Changements** :
  - `AvisRead` : ajout de `role: str` (lu directement depuis le modèle, `from_attributes=True`
    le gère sans changement de code). Aucune route ni schéma d'entrée ne change :
    `POST /reservations/{reservation_id}/avis` reste la seule route, `AvisCreate` reste
    `note`/`commentaire` uniquement — c'est le risque de sécurité identifié par la fiche
    (section 6.2) qui justifie de ne jamais ouvrir `role` en entrée.
  - `get_avis_service(db) -> AvisService(AvisRepository(db), ReservationRepository(db),
    ItemRepository(db))`.
- **Tests à écrire** (ajoutés à `test_avis_api.py`, les tests `test_ac_02_*` existants restent
  inchangés et doivent continuer à passer) :
  - `test_ac_04_1_avis_proprietaire_cree_sur_reservation_terminee` : propriétaire note
    l'emprunteur → 201, `role == "proprietaire"`.
  - `test_ac_04_2_avis_proprietaire_double_refuse` : propriétaire note deux fois la même
    réservation → 409 à la deuxième.
  - `test_ac_04_3_avis_proprietaire_refuse_si_pas_proprietaire` : l'emprunteur lui-même et un
    tiers tentent de noter "en tant que propriétaire" → 403 pour les deux comptes qui ne sont
    pas `item.owner_id`.
  - `test_ac_04_4_avis_proprietaire_refuse_si_pret_non_termine` : réservation `active` puis
    `annulee` → 409 dans les deux cas, côté propriétaire.
  - `test_ac_04_5_avis_proprietaire_note_hors_intervalle_rejetee` : `note=0` et `note=6`,
    auteur propriétaire → 422 chacun.
  - `test_ac_04_6_avis_proprietaire_anonyme_refuse` : sans jeton → 401.
  - `test_ac_04_7_avis_proprietaire_reservation_inexistante` : id inexistant → 404.
  - `test_ac_04_1_bis_avis_croises_sur_meme_reservation` : emprunteur ET propriétaire notent
    chacun la même réservation `terminee` → les deux réponses sont 201.
- **Critères d'acceptation couverts** : AC-04.1, AC-04.2, AC-04.3, AC-04.4, AC-04.5, AC-04.6,
  AC-04.7.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k test_avis_api
  ```

### Étape 4 — Réputation emprunteur exposée dans `ReservationRead`

- **Objectif** : afficher la moyenne et le nombre d'avis reçus par l'emprunteur d'une
  réservation, sur `GET /reservations` et `GET /reservations/{id}`.
- **Fichiers touchés** :
  - `backend/app/schemas/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/api/deps.py` (`get_reservation_service` mis à jour)
  - `backend/tests/test_reputation_emprunteur.py` (nouveau)
  - `backend/tests/test_authorization.py`, `backend/tests/test_avis_modele.py`,
    `backend/tests/test_avis_service.py` (effet de bord : ces fichiers construisent
    `ReservationService(ReservationRepository(db), ItemRepository(db))` directement ; le
    changement de signature du constructeur impose d'y ajouter `AvisRepository(db)` en
    troisième argument)
- **Changements** :
  - `ReservationRead` gagne `emprunteur_note_moyenne: float | None` et
    `emprunteur_nombre_avis: int`.
  - `ReservationService.__init__(self, reservations: ReservationRepository, items:
    ItemRepository, avis: AvisRepository)`.
  - `ReservationService.get()` et `.list()` appellent, pour chaque réservation renvoyée,
    `self.avis.stats_for_emprunteur(reservation.borrower_id)` et posent
    `reservation.emprunteur_note_moyenne`/`reservation.emprunteur_nombre_avis` avant de la
    retourner (même mécanique que `ItemService._avec_reputation`).
  - `get_reservation_service(db) -> ReservationService(ReservationRepository(db),
    ItemRepository(db), AvisRepository(db))`.
- **Tests à écrire** :
  - `test_ac_05_1_reputation_emprunteur_affichee` : un emprunteur a reçu un avis
    `role="proprietaire"` sur une réservation, puis en initie une seconde (avec un autre objet
    ou un autre propriétaire) → `GET /reservations?item_id=...` et `GET
    /reservations/{id}` renvoient `emprunteur_note_moyenne` (arrondi à une décimale) et
    `emprunteur_nombre_avis` cohérents avec l'avis reçu, y compris sur une réservation
    différente de celle qui a généré l'avis.
  - `test_ac_05_2_pas_encore_davis_emprunteur` : emprunteur n'ayant reçu aucun avis
    `proprietaire` → `emprunteur_note_moyenne is None`, `emprunteur_nombre_avis == 0`.
- **Critères d'acceptation couverts** : AC-05.1, AC-05.2.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k test_reputation_emprunteur
  ```

### Étape 5 — Frontend

- **Objectif** : formulaire "Noter l'emprunteur" côté propriétaire, affichage de la réputation
  emprunteur dans la liste des réservations de la page objet.
- **Fichiers touchés** :
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - Dans le tableau "Reservations" existant, afficher pour l'emprunteur de chaque réservation :
    `reservation.emprunteur_note_moyenne` + `/ 5 (N avis)` si non `none`, sinon "Pas encore
    d'avis".
  - Pour chaque réservation `"terminee"` dont `current_user.id == item.owner_id`, ajouter un
    second `<details>` "Noter l'emprunteur" avec le même formulaire (note 1-5 + commentaire
    optionnel), postant sur la même route `POST /reservations/{{ reservation.id }}/avis` déjà
    gérée par `frontend/app/routers/reservations.py::laisser_avis` (aucun changement de ce
    fichier).
  - Aucun changement à `api_client.py`.
- **Tests à écrire** : aucun test automatisé ; vérification par la recette manuelle (section 6).
- **Critères d'acceptation couverts** : aucun AC supplémentaire au-delà de ceux déjà couverts
  côté API (US-04/US-05).
- **Vérification** : recette manuelle (section 6).

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-04.1 | `test_ac_04_1_avis_proprietaire_cree_sur_reservation_terminee` | 3 |
| AC-04.2 | `test_ac_04_2_avis_proprietaire_double_refuse` | 3 |
| AC-04.3 | `test_ac_04_3_avis_proprietaire_refuse_si_pas_proprietaire` | 3 |
| AC-04.4 | `test_ac_04_4_avis_proprietaire_refuse_si_pret_non_termine` | 3 |
| AC-04.5 | `test_ac_04_5_avis_proprietaire_note_hors_intervalle_rejetee` | 3 |
| AC-04.6 | `test_ac_04_6_avis_proprietaire_anonyme_refuse` | 3 |
| AC-04.7 | `test_ac_04_7_avis_proprietaire_reservation_inexistante` | 3 |
| AC-05.1 | `test_ac_05_1_reputation_emprunteur_affichee` | 4 |
| AC-05.2 | `test_ac_05_2_pas_encore_davis_emprunteur` | 4 |

## 5. Migration et retour arrière

- **Upgrade** (détail des étapes en section 3, étape 1) : réversible dans le sens strict
  "rejoue sans erreur sur les données réelles actuelles", et sans perte : la colonne `role` est
  ajoutée `nullable=True`, puis backfillée à `'emprunteur'` pour toutes les lignes existantes
  (les seules possibles en V1), puis seulement rendue `NOT NULL`. Aucune ligne existante n'est
  supprimée ni modifiée dans ses autres colonnes.
- **Downgrade : non-trivial, et explicitement pas totalement non destructif.** La contrainte V1
  était `UNIQUE(reservation_id)` : au plus un avis par réservation. Après que cette feature a
  tourné, une réservation peut avoir deux lignes `avis` (une `emprunteur`, une `proprietaire`).
  Revenir à `UNIQUE(reservation_id)` interdit par construction de garder les deux. Séquence
  retenue pour `downgrade()` : compter/logguer les lignes `role='proprietaire'` (avertissement
  explicite, jamais une suppression silencieuse) → les supprimer → `op.drop_constraint(
  'avis_role_valide', ...)` → `op.drop_constraint('avis_reservation_id_role_unique', ...)` →
  `op.create_unique_constraint('avis_reservation_id_unique', 'avis', ['reservation_id'])` →
  `op.drop_column('avis', 'role')`. Documenté dans le docstring de `downgrade()`.
- **Retrait "doux" recommandé en alternative** : si l'on veut annuler la feature sans perdre les
  avis `proprietaire`, ne pas jouer `alembic downgrade` — revert des commits des étapes 5 → 2
  seulement, laisser la migration de l'étape 1 en place. Les lignes `role='proprietaire'`
  restent en base, inertes, jusqu'à une décision ultérieure.

## 6. Recette manuelle

1. Avant la migration sur une base contenant déjà des avis, compter les lignes à backfiller
   (`SELECT count(*) FROM avis` avant upgrade, pour avoir une référence).
2. Appliquer la migration (`alembic upgrade head`), vérifier que toutes les lignes `avis`
   préexistantes ont `role='emprunteur'`.
3. Se connecter en tant que propriétaire d'un objet ayant une réservation `terminee` (créée par
   un autre compte). Sur la page de l'objet, un formulaire "Noter l'emprunteur" apparaît à côté
   du formulaire "Laisser un avis". Soumettre une note de 2 avec un commentaire → l'avis est
   créé.
4. Retenter de noter le même emprunteur sur la même réservation → 409.
5. Se connecter en tant qu'emprunteur sur une réservation différente (même personne, autre
   objet ou autre propriétaire) : vérifier que la ligne de réservation affiche la réputation
   emprunteur correspondant à l'avis reçu à l'étape 3, même sur une réservation différente.
6. Consulter un objet dont l'emprunteur n'a jamais été noté par un propriétaire : "Pas encore
   d'avis" s'affiche pour cette réputation-emprunteur, sans se mélanger à la réputation d'objet.
7. Tenter de noter un emprunteur en tant que tiers, via l'API directement → 403.
8. Tenter de noter un emprunteur sur une réservation encore `active` → 409.
