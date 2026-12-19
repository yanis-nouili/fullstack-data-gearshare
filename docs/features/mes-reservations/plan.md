# Plan d'implémentation — mes-reservations

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-06 (consulter mes réservations), US-07 (filtrer par
  statut), US-08 (agir directement depuis la liste). C'est le MVP complet (section 8 de la
  fiche).
- Hors plan (V2, section 8 de la fiche) : pagination, tri par date/objet.
- Hors plan (hors périmètre, section 5 de la fiche) : notifications de rappel, recherche par
  objet/utilisateur, vue groupée par objet.

## 2. Décisions retenues

Reprise de la section 7 de la fiche (route dédiée `GET /reservations/mes-reservations`, filtre
de statut côté backend, réservations `annulee` masquées par défaut, auto-réservation ignorée
comme en V2 notation-emprunteur), plus décisions techniques prises en écrivant ce plan :

- **Aucun changement à `GET /reservations` ni `GET /reservations/{id}` existants.** Ni leur
  comportement, ni leur schéma de sortie `ReservationRead`, ni la signature de
  `ReservationService`/`ReservationRepository` existants. La nouvelle capacité de lecture est
  entièrement additive : deux nouvelles méthodes de repository, une nouvelle méthode de
  service, une nouvelle route, deux nouveaux schémas. Conséquence directe : **aucun test
  existant qui instancie `ReservationService(...)` ou `AvisService(...)` directement
  (`backend/tests/test_authorization.py`, `test_avis_modele.py`, `test_avis_service.py`) n'a
  besoin d'être modifié** — vérifié explicitement, contrairement à la feature
  notation-emprunteur où l'ajout d'un repository au constructeur avait cassé ces mêmes
  fichiers.
- **Pas de nouvelle colonne ni de nouvelle relation.** `Reservation.item` et
  `Reservation.borrower` existent déjà (relations déjà définies dans
  `backend/app/models/reservation.py`) et suffisent à peupler le titre de l'objet et le nom de
  l'emprunteur affichés sur la nouvelle page — aucune migration, section 5 de ce plan est donc
  vide par construction.
- **Deux nouvelles méthodes de repository, une par section, avec eager loading pour éviter le
  N+1 identifié par la fiche (section 6.2)** :
  - `ReservationRepository.list_emprunts(borrower_id, *, statuts: list[str]) -> list[Reservation]`
    — `WHERE borrower_id = :borrower_id AND statut IN :statuts`, avec
    `selectinload(Reservation.item)` et `selectinload(Reservation.borrower)` pour que l'accès
    ultérieur à `reservation.item.titre` / `reservation.borrower.display_name` ne déclenche pas
    de requête par ligne.
  - `ReservationRepository.list_prets(owner_id, *, statuts: list[str]) -> list[Reservation]` —
    une seule requête avec `JOIN Item ON Reservation.item_id = Item.id WHERE Item.owner_id =
    :owner_id AND statut IN :statuts` (c'est la jointure que la fiche demande explicitement de
    faire en une requête, jamais en itérant objet par objet), mêmes `selectinload`.
  - Tri : `ORDER BY date_debut DESC` dans les deux cas (plus récent en premier ; la fiche exclut
    tout tri personnalisé au-delà de l'ordre par défaut, donc cet ordre fixe est suffisant et ne
    sera pas paramétrable).
- **Filtre de statut : un seul statut à la fois, validé par le type de la route, pas par le
  service.** `GET /reservations/mes-reservations?statut=...` accepte
  `Literal["active", "terminee", "annulee"] | None` — une valeur hors de cet ensemble est
  rejetée en 422 par FastAPI/Pydantic avant même d'atteindre le service, cohérent avec le
  principe AGENTS.md "aucune `HTTPException` dans un service". Si `statut` est absent, le
  service applique la liste par défaut `["active", "terminee"]` (masque `annulee`, décision B
  de la fiche section 7).
- **Nouvelle méthode de service `ReservationService.mes_reservations(*, user_id: int, statut:
  str | None) -> tuple[list[Reservation], list[Reservation]]`.** `user_id` ne vient jamais d'un
  paramètre de requête — uniquement de `CurrentUser.id` au niveau du router, jamais exposé en
  paramètre de l'API (c'est tout le risque de sécurité identifié par la fiche section 6.2 :
  aucun paramètre `user_id`/`role` n'existe dans cette route, donc rien à vérifier côté client).
  Le service appelle `list_emprunts`/`list_prets`, puis réutilise `_avec_reputation_emprunteur`
  déjà existante (même mécanique que pour `GET /reservations`), et ajoute une nouvelle
  décoration symétrique `_avec_item_titre` qui pose `reservation.item_titre` et
  `reservation.emprunteur_display_name` comme attributs Python non flushés — exactement le même
  motif que `_avec_reputation_emprunteur`/`ItemService._avec_reputation`, pas une nouvelle
  convention.
- **Piège d'ordre des routes FastAPI, à traiter explicitement.** `GET
  /reservations/{reservation_id}` utilise un paramètre de chemin sans convertisseur explicite
  (`int` est validé après coup par Pydantic, pas par la regex de route de Starlette) : une
  requête vers `/reservations/mes-reservations` **matcherait d'abord cette route existante** si
  elle est enregistrée en premier (la chaîne "mes-reservations" matche n'importe quel segment
  non vide), et échouerait en 422 (échec de conversion en `int`) sans jamais atteindre la
  nouvelle route. **La nouvelle route `GET /reservations/mes-reservations` doit donc être
  déclarée avant `GET /reservations/{reservation_id}`** dans
  `backend/app/routers/reservations.py`. Un test de régression dédié vérifie explicitement ce
  point (étape 3).
- **Nouveaux schémas, pas d'extension de `ReservationRead`** : `ReservationMineRead(ReservationRead)`
  ajoute `item_titre: str` et `emprunteur_display_name: str` ; `MesReservationsRead` porte
  `emprunts: list[ReservationMineRead]` et `prets: list[ReservationMineRead]`. `ReservationRead`
  lui-même n'est pas touché (pas de régression possible sur `GET /reservations`).
- **Cas limite auto-réservation : ignoré, documenté comme limitation connue** (même décision
  qu'en V2 notation-emprunteur, confirmée par la fiche section 9). Si `borrower_id ==
  item.owner_id`, la réservation apparaît à la fois dans "mes emprunts" et dans "mes prêts",
  sans déduplication ni traitement spécial. Pas de test dédié à ce comportement (il est
  volontairement non traité), seulement une mention dans ce plan et dans la recette manuelle.
- **Frontend : réutilisation des 3 routes d'action existantes
  (`annuler_reservation`/`cloturer_reservation`/`laisser_avis` dans
  `frontend/app/routers/reservations.py`), avec un nouveau champ de formulaire optionnel
  `retour`.** Aujourd'hui, ces trois handlers redirigent toujours vers `/items/{item_id}` en cas
  de succès, et rerendent toujours `items/detail.html` en cas d'erreur 409/422 — ils ne savent
  pas qu'ils pourraient être appelés depuis une autre page. Décision : ajouter
  `retour: Annotated[str | None, Form()] = None` à chacun des trois handlers.
  - `retour is None` (valeur par défaut) → comportement actuel strictement inchangé (les forms
    déjà présentes dans `items/detail.html` ne sont pas modifiées, donc aucune régression).
  - `retour == "mes-reservations"` → succès : `RedirectResponse("/mes-reservations", ...)` ;
    erreur 409/422 : rerend `reservations/mes_reservations.html` (après avoir rappelé
    `api_client.get_mes_reservations(token)` pour réobtenir une liste à jour), avec le même
    message d'erreur affiché sans faire disparaître le reste de la liste (AC-08.3).
  - Pour limiter la duplication entre les trois handlers, une fonction privée
    `_erreur_ou_succes(request, token, exc_ou_none, retour, item_id)` factorise le branchement
    succès/erreur × item/mes-reservations. Ce n'est pas une règle métier (aucune logique
    d'autorisation n'y est ajoutée), seulement un aiguillage de rendu, ce qui reste cohérent
    avec le rôle "frontend = rendu" d'AGENTS.md.
  - Champ `item_id` : reste obligatoire dans les trois handlers comme aujourd'hui (nécessaire
    pour retrouver l'item en cas d'erreur sur le flux "item", et pour republier le bon
    `item_id` dans le flux "mes-reservations" si besoin) ; les nouveaux formulaires de
    `mes_reservations.html` le renseignent avec `reservation.item_id` comme le fait déjà
    `items/detail.html`.

## 3. Étapes

### Étape 1 — Repository : lecture "mes emprunts" / "mes prêts"

- **Objectif** : ajouter la capacité de lecture filtrée par rôle (emprunteur / propriétaire) et
  par statut, en une requête par section, sans toucher aux méthodes existantes.
- **Fichiers touchés** :
  - `backend/app/repositories/reservation.py`
  - `backend/tests/test_reservation_repository.py` (nouveau)
- **Changements** :
  - `ReservationRepository.list_emprunts(self, borrower_id: int, *, statuts: list[str]) ->
    list[Reservation]` : `select(Reservation).options(selectinload(Reservation.item),
    selectinload(Reservation.borrower)).where(Reservation.borrower_id == borrower_id,
    Reservation.statut.in_(statuts)).order_by(Reservation.date_debut.desc())`.
  - `ReservationRepository.list_prets(self, owner_id: int, *, statuts: list[str]) ->
    list[Reservation]` : même structure, `.join(Item, Reservation.item_id ==
    Item.id).where(Item.owner_id == owner_id, Reservation.statut.in_(statuts))`, mêmes
    `selectinload`.
  - Import ajouté : `from sqlalchemy.orm import selectinload`, `from app.models.item import
    Item`.
- **Tests à écrire** :
  - `test_list_emprunts_filtre_par_borrower_et_statut` : bob emprunte un objet d'alice (active)
    et un autre (annulée) ; `list_emprunts(bob.id, statuts=["active"])` ne renvoie que la
    première.
  - `test_list_emprunts_exclut_les_reservations_dont_on_n_est_pas_emprunteur` : une réservation
    de carol n'apparaît jamais dans `list_emprunts(bob.id, ...)`.
  - `test_list_prets_filtre_par_owner_via_item` : bob réserve l'objet d'alice ; `list_prets(
    alice.id, statuts=["active"])` renvoie cette réservation sans qu'alice soit `borrower_id`
    nulle part (vérifie que le filtre passe bien par `Item.owner_id`, pas par une colonne qui
    n'existe pas sur `Reservation`).
  - `test_list_prets_exclut_les_objets_dont_on_n_est_pas_proprietaire` : un item de carol avec
    une réservation n'apparaît jamais dans `list_prets(alice.id, ...)`.
  - `test_list_emprunts_et_prets_tries_par_date_debut_desc` : deux réservations à des dates
    différentes, vérifie l'ordre renvoyé.
- **Critères d'acceptation couverts** : aucun directement (étape de base pour US-06/US-07).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k test_reservation_repository
  ```

### Étape 2 — Service : `ReservationService.mes_reservations()`

- **Objectif** : assembler les deux listes avec le filtre de statut par défaut (masquer
  `annulee`), en réutilisant la décoration de réputation déjà existante et en ajoutant la
  décoration "titre de l'objet / nom de l'emprunteur".
- **Fichiers touchés** :
  - `backend/app/services/reservation.py`
  - `backend/tests/test_reservation_service_mes_reservations.py` (nouveau)
- **Changements** :
  - Constante de module `STATUTS_PAR_DEFAUT = ["active", "terminee"]`.
  - `ReservationService._avec_item_titre(self, reservation: Reservation) -> Reservation` : pose
    `reservation.item_titre = reservation.item.titre` et
    `reservation.emprunteur_display_name = reservation.borrower.display_name` (attributs
    Python, jamais flushés — même motif que `_avec_reputation_emprunteur`).
  - `ReservationService.mes_reservations(self, *, user_id: int, statut: str | None = None) ->
    tuple[list[Reservation], list[Reservation]]` : `statuts = [statut] if statut is not None
    else STATUTS_PAR_DEFAUT` ; renvoie `([self._avec_item_titre(self._avec_reputation_emprunteur(r))
    for r in self.reservations.list_emprunts(user_id, statuts=statuts)], [...] pour
    list_prets(...))`.
  - Aucune vérification d'autorisation à écrire : `user_id` est toujours l'identité de
    l'appelant, jamais vérifiée contre une ressource tierce (il n'y a rien à vérifier, la
    requête ne porte que sur les données de cet utilisateur par construction de la requête
    SQL).
- **Tests à écrire** :
  - `test_mes_reservations_separe_emprunts_et_prets` : bob emprunte l'objet d'alice ; côté bob,
    `mes_reservations` renvoie la réservation dans `emprunts` et une liste `prets` vide ; côté
    alice, l'inverse.
  - `test_mes_reservations_statut_absent_masque_annulee_par_defaut` : une réservation `active`
    et une `annulee` pour le même utilisateur ; `mes_reservations(user_id=..., statut=None)` ne
    renvoie que l'active, dans la section concernée.
  - `test_mes_reservations_statut_explicite_annulee_la_fait_apparaitre` : même donnée,
    `statut="annulee"` renvoie la réservation annulée (et pas l'active).
  - `test_mes_reservations_decore_item_titre_et_nom_emprunteur` : vérifie que
    `reservation.item_titre` et `reservation.emprunteur_display_name` sont correctement peuplés
    des deux côtés (emprunts et prêts).
  - `test_mes_reservations_isolation_entre_deux_utilisateurs` (sécurité) : alice et carol ont
    chacune une réservation sans lien l'une avec l'autre (objets et emprunteurs différents) ;
    `mes_reservations(user_id=alice.id)` ne contient jamais la réservation de carol, ni dans
    `emprunts` ni dans `prets`, et réciproquement.
- **Critères d'acceptation couverts** : aucun directement (couverture dupliquée au niveau
  service ; couverture officielle à l'étape 3).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k test_reservation_service_mes_reservations
  ```

### Étape 3 — API : `GET /reservations/mes-reservations`

- **Objectif** : exposer `mes_reservations` via une route dédiée, dérivant l'identité
  uniquement du jeton, déclarée avant `/{reservation_id}` pour éviter le piège d'ordre de
  routes décrit en section 2.
- **Fichiers touchés** :
  - `backend/app/schemas/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_mes_reservations_api.py` (nouveau)
- **Changements** :
  - `ReservationMineRead(ReservationRead)` : ajoute `item_titre: str`,
    `emprunteur_display_name: str`.
  - `MesReservationsRead(BaseModel)` : `emprunts: list[ReservationMineRead]`, `prets:
    list[ReservationMineRead]`.
  - Dans `backend/app/routers/reservations.py`, **ajouter la nouvelle route juste après
    `create_reservation` et avant `list_reservations`/`get_reservation`** (concrètement : avant
    toute route avec un paramètre de chemin) :
    ```python
    @router.get("/mes-reservations", response_model=MesReservationsRead)
    def mes_reservations(
        current_user: CurrentUser,
        service: ReservationServiceDep,
        statut: Literal["active", "terminee", "annulee"] | None = Query(default=None),
    ) -> MesReservationsRead:
        emprunts, prets = service.mes_reservations(user_id=current_user.id, statut=statut)
        return MesReservationsRead(emprunts=emprunts, prets=prets)
    ```
  - Import ajouté : `from typing import Literal`.
- **Tests à écrire** :
  - `test_ac_06_1_mes_emprunts_affiche_mes_reservations_en_tant_qu_emprunteur` : bob emprunte
    l'objet d'alice → `GET /reservations/mes-reservations` côté bob renvoie la réservation dans
    `emprunts`, avec `item_titre`.
  - `test_ac_06_2_mes_prets_affiche_les_reservations_de_mes_objets` : côté alice, la même
    réservation apparaît dans `prets`, avec `emprunteur_display_name`.
  - `test_ac_06_3_aucune_reservation_renvoie_listes_vides` : carol, sans aucune réservation ni
    objet réservé → `emprunts == []` et `prets == []`.
  - `test_ac_06_4_anonyme_recoit_401` : sans jeton → 401, `WWW-Authenticate: Bearer` (cohérent
    avec les autres routes du router, redirection gérée côté frontend à l'étape 4).
  - `test_ac_06_5_reservation_d_un_tiers_sans_lien_est_invisible` (sécurité) : une réservation
    entre bob et l'objet d'alice n'apparaît dans aucune des deux listes de carol.
  - `test_ac_07_1_filtre_statut_restreint_les_deux_sections` : bob a une réservation `active`
    et une `terminee` (sur deux objets différents) ; `?statut=active` ne renvoie que l'active
    dans `emprunts`.
  - `test_ac_07_2_sans_filtre_les_annulees_sont_masquees` : reprise du test service, vérifié au
    niveau HTTP.
  - `test_ac_07_3_filtre_sans_resultat_renvoie_liste_vide` : `?statut=annulee` sans aucune
    réservation annulée → `emprunts == []`.
  - `test_statut_invalide_renvoie_422` : `?statut=en_cours` → 422 (valeur hors de l'énumération
    `Literal`).
  - `test_route_mes_reservations_n_est_pas_capturee_par_reservation_id` (régression explicite
    du piège d'ordre de routes) : `GET /reservations/mes-reservations` sans aucune donnée en
    base renvoie 200 (listes vides), jamais 422 — si la route était déclarée après
    `/{reservation_id}`, ce test échouerait avec un 422 de conversion `int`.
- **Critères d'acceptation couverts** : AC-06.1, AC-06.2, AC-06.3, AC-06.4, AC-06.5, AC-07.1,
  AC-07.2, AC-07.3.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k "mes_reservations"
  ```

### Étape 4 — Frontend : page "Mes réservations"

- **Objectif** : nouvelle page listant les deux sections avec filtre et actions directes,
  réutilisant les routes d'action existantes sans dupliquer leur logique métier.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/reservations.py`
  - `frontend/app/templates/reservations/mes_reservations.html` (nouveau)
  - `frontend/app/templates/base.html`
- **Changements** :
  - `api_client.py` : `get_mes_reservations(self, token: str | None, *, statut: str | None =
    None) -> dict[str, Any]` → `self._send("GET", "/reservations/mes-reservations",
    token=token, params={"statut": statut} if statut else {})`.
  - `routers/reservations.py` :
    - nouvelle route `GET /mes-reservations` (`response_class=HTMLResponse`, import
      `HTMLResponse` ajouté) : appelle `api_client.get_mes_reservations(token,
      statut=statut)` directement (pas de try/except 401 — l'anonyme déclenche `ApiError(401)`,
      déjà géré globalement par `api_error_page` dans `frontend/app/main.py`, qui redirige vers
      `/connexion?suivant=/mes-reservations` : couvre AC-06.4 sans code supplémentaire).
    - ajout du champ `retour: Annotated[str | None, Form()] = None` à `annuler_reservation`,
      `cloturer_reservation`, `laisser_avis`, et de la fonction privée `_erreur_ou_succes`
      décrite en section 2, utilisée par les trois handlers pour factoriser le branchement
      succès/erreur × item/mes-reservations.
  - `templates/reservations/mes_reservations.html` : étend `base.html` ; formulaire `GET` de
    filtre (`<select name="statut">` avec options vide/"active"/"terminee"/"annulee") ; deux
    sections "Mes emprunts" / "Mes prêts", chacune un tableau si non vide, sinon "Aucune
    réservation pour le moment." ; pour chaque ligne, reprise des mêmes formulaires d'action que
    `items/detail.html` (annuler si `active` et emprunteur ou propriétaire ; clôturer si
    `active` et propriétaire ; "Laisser un avis" si `terminee` et emprunteur sans avis déjà
    laissé ; "Noter l'emprunteur" si `terminee` et propriétaire), avec en plus le champ caché
    `<input type="hidden" name="retour" value="mes-reservations">`.
  - `templates/base.html` : dans `nav-droite`, `{% if current_user %}` ajoute `<a
    href="/mes-reservations">Mes réservations</a>` avant le bouton de déconnexion.
- **Tests à écrire** : aucun test automatisé (pas de suite pytest côté frontend dans ce projet) ;
  vérification par la recette manuelle (section 6).
- **Critères d'acceptation couverts** : aucun AC supplémentaire au-delà de ceux déjà couverts
  côté API (AC-08.1, AC-08.2, AC-08.3 vérifiés uniquement en recette manuelle, pas par un test
  automatisé, faute d'infrastructure de test frontend existante).
- **Vérification** : recette manuelle (section 6).

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-06.1 | `test_ac_06_1_mes_emprunts_affiche_mes_reservations_en_tant_qu_emprunteur` | 3 |
| AC-06.2 | `test_ac_06_2_mes_prets_affiche_les_reservations_de_mes_objets` | 3 |
| AC-06.3 | `test_ac_06_3_aucune_reservation_renvoie_listes_vides` | 3 |
| AC-06.4 | `test_ac_06_4_anonyme_recoit_401` | 3 |
| AC-06.5 | `test_ac_06_5_reservation_d_un_tiers_sans_lien_est_invisible` | 3 |
| AC-07.1 | `test_ac_07_1_filtre_statut_restreint_les_deux_sections` | 3 |
| AC-07.2 | `test_ac_07_2_sans_filtre_les_annulees_sont_masquees` | 3 |
| AC-07.3 | `test_ac_07_3_filtre_sans_resultat_renvoie_liste_vide` | 3 |
| AC-08.1 | recette manuelle (section 6, étape 3) | 4 |
| AC-08.2 | recette manuelle (section 6, étape 4) | 4 |
| AC-08.3 | recette manuelle (section 6, étape 5) | 4 |

## 5. Migration et retour arrière

- Aucune migration : aucune colonne, table ou contrainte nouvelle (section 6.1 de la fiche,
  confirmé par l'étape 1 de ce plan qui ne touche que des méthodes de lecture sur des
  relations déjà existantes).
- Retour arrière : revert des commits des étapes 1 à 4. Aucune donnée n'est créée ni modifiée
  par cette feature (lecture seule, hors réutilisation des actions déjà existantes qui ne
  changent pas de comportement) — un revert est donc sans risque pour les données.

## 6. Recette manuelle

1. Se connecter en tant qu'alice (propriétaire d'un objet) et bob (emprunteur) ayant chacun une
   réservation `active` l'un envers l'autre. Visiter `/mes-reservations` côté bob : la
   réservation apparaît dans "Mes emprunts", avec le titre de l'objet d'alice. Côté alice, la
   même réservation apparaît dans "Mes prêts", avec le nom de bob.
2. Côté alice, cliquer sur "Clôturer" depuis `/mes-reservations` : la réservation passe à
   "terminee" sans quitter la page.
3. Côté bob, une fois la réservation `terminee`, utiliser le formulaire "Laisser un avis"
   affiché sur la ligne depuis `/mes-reservations` : l'avis est créé, un message de succès
   s'affiche, le reste de la liste reste visible.
4. Retenter le même avis une seconde fois depuis `/mes-reservations` : message d'erreur clair
   affiché, le reste de la liste (y compris les autres réservations) reste affiché sans
   disparaître (AC-08.3).
5. Utiliser le filtre de statut (`?statut=annulee`) sur une réservation annulée créée au
   préalable : elle apparaît uniquement avec ce filtre, pas par défaut.
6. Se connecter avec un troisième compte sans aucune réservation ni objet réservé par
   personne : les deux sections affichent "Aucune réservation pour le moment."
7. Se déconnecter et tenter de visiter `/mes-reservations` directement : redirection vers
   `/connexion`.
8. Cas limite connu (non corrigé, juste à vérifier qu'il ne casse rien) : créer une réservation
   où l'emprunteur est aussi le propriétaire de l'objet (si possible via l'API directement, ce
   cas n'étant pas bloqué par le code existant) ; vérifier que `/mes-reservations` affiche cette
   réservation dans les deux sections sans erreur serveur.
