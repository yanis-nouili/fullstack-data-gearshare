# Plan d'implémentation — favoris

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-09 (ajouter un objet à mes favoris), US-10 (retirer un
  objet de mes favoris), US-11 (consulter mes favoris). C'est le MVP complet (section 8 de la
  fiche).
- Hors plan (V2, section 8 de la fiche) : notification de redisponibilité, tri des favoris.
- Hors plan (hors périmètre, section 5 de la fiche) : partage de liste, compteur public de
  favoris sur un objet.

## 2. Décisions retenues

Reprise de la section 7 de la fiche (deux routes dédiées `POST`/`DELETE /items/{id}/favori`,
affichage normal des objets indisponibles avec leur statut), plus décisions techniques prises en
écrivant ce plan :

- **Nouvelle table `favoris` et nouveau modèle `Favori`, aucun changement aux modèles `Item` et
  `User` existants.** `Favori` porte deux relations à sens unique (`item`, `user`, sans
  `back_populates`) pour permettre l'eager loading lors de la lecture (`selectinload`), mais
  `Item` et `User` ne gagnent pas de collection `favoris` : rien dans ce plan n'a besoin de
  naviguer `item.favoris` ou `user.favoris`, `FavoriRepository` interroge toujours directement
  la table `favoris` par `user_id`/`item_id`. Conséquence directe : **aucun test existant qui
  instancie `ItemService(...)` ou `ReservationService(...)` directement
  (`backend/tests/test_authorization.py`, `test_avis_modele.py`, `test_avis_service.py`,
  `test_reservation_service_mes_reservations.py`) n'a besoin d'être modifié**, car leurs
  signatures ne changent pas.
- **Cascade à la base de données, pas au niveau ORM.** Les deux clés étrangères de `Favori`
  (`user_id` → `users.id`, `item_id` → `items.id`) portent chacune `ondelete="CASCADE"`, comme
  `avis.reservation_id_fkey`. Comme `ItemService.delete`/la suppression d'un `User` passent par
  `self.db.delete(...)` suivi d'un `flush()` qui émet un `DELETE` SQL réel, la suppression en
  cascade des favoris se fait au niveau PostgreSQL sans qu'aucune relation ORM
  `cascade="all, delete-orphan"` ne soit nécessaire sur `Item`/`User` — cohérent avec la décision
  ci-dessus de ne pas toucher ces deux modèles.
- **Contrainte d'unicité `UNIQUE(user_id, item_id)`** portée par la table, comme décrit en
  section 6.1 de la fiche ; le doublon (AC-09.2) est néanmoins détecté et rejeté en 409 **par le
  service avant l'insertion** (lecture puis décision), pas en laissant remonter une violation de
  contrainte SQL, pour rester cohérent avec le principe "pas de `HTTPException`/erreur SQL brute
  dans un service" déjà appliqué pour les autres contraintes d'unicité du projet (ex.
  `EmailDejaUtilise` dans `AuthService`).
- **Nouveau `FavoriService`, construit directement avec `ItemRepository` et `AvisRepository`,
  jamais avec `ItemService`.** Même principe que `AvisService` (qui utilise `ItemRepository` et
  `ReservationRepository` directement pour vérifier la propriété, sans dépendre de
  `ItemService`/`ReservationService`) : cela évite tout risque de divergence de comportement si
  `ItemService.get` change un jour, et n'introduit aucune dépendance circulaire entre services.
  Règles portées par ce service, jamais par le router :
  - `ajouter(*, user_id: int, item_id: int) -> Favori` : 404 (`RessourceIntrouvable`) si l'item
    n'existe pas ; 403 (`AccesRefuse`) si `item.owner_id == user_id` (AC-09.3) ; 409
    (`ConflitMetier`) si un favori existe déjà pour ce couple (AC-09.2) ; sinon création. Aucune
    vérification de `item.disponible` : un objet indisponible peut être mis en favori (décision
    de cadrage, section 6.2 de la fiche implicite et confirmée par le Q&A de cadrage).
  - `retirer(*, user_id: int, item_id: int) -> None` : 404 (`RessourceIntrouvable`) si aucun
    favori n'existe pour ce couple (AC-10.2) — **y compris si l'item lui-même n'existe plus**,
    le favori ayant déjà été supprimé par la cascade FK au moment de la suppression de l'item,
    donc le même code 404 couvre les deux cas sans distinction nécessaire.
  - `lister(*, user_id: int) -> list[Item]` : renvoie les objets favoris de l'utilisateur
    authentifié, décorés de leur réputation comme `ItemService._avec_reputation` (note_moyenne,
    nombre_avis), jamais filtrés par `user_id` passé en paramètre côté client — seul
    `CurrentUser.id` alimente cet argument, jamais une query string (c'est le risque de sécurité
    que l'AC-11.4 vérifie explicitement).
- **Le service renvoie des `Item`, pas des `Favori`, pour `lister`.** La route `GET /favoris`
  réutilise donc le schéma `ItemRead` déjà existant (`backend/app/schemas/item.py`) — pas de
  nouveau schéma de sortie pour la liste, cohérent avec l'affichage demandé (titre, tarif,
  disponibilité, réputation) qui est exactement ce que `ItemRead` expose déjà pour
  `GET /items`/`GET /items/{id}`.
- **Pas de corps de réponse pour `POST`/`DELETE /items/{id}/favori`.** Par symétrie avec
  `DELETE /items/{item_id}` existant (`status_code=204, response_class=Response`), `POST
  /items/{id}/favori` renvoie `201` sans corps et `DELETE /items/{id}/favori` renvoie `204` sans
  corps. Le frontend n'a besoin d'aucune donnée de retour : après l'action, il redirige vers la
  page d'où vient la requête (détail d'objet ou liste de favoris).
- **Nouveau fichier `backend/app/routers/favoris.py`, sans préfixe commun.** Les trois routes
  ont des chemins différents (`/items/{item_id}/favori` × 2, `/favoris`) : un préfixe unique
  d'`APIRouter` ne conviendrait à aucun des deux groupes, donc chaque route porte son chemin
  complet, comme le fait déjà `backend/app/routers/items.py` pour ses propres routes (pas de
  dépendance d'authentification au niveau du router non plus — chaque route déclare
  `current_user: CurrentUser` directement dans sa signature, même style que `items.py`, pas le
  style "dépendance de router" de `reservations.py`). Pas de conflit d'ordre de route à gérer :
  `/items/{item_id}/favori` est un chemin plus long que `/items/{item_id}` existant et ne peut
  jamais être capturé par lui ou l'inverse (Starlette matche le nombre de segments).
- **Nom de méthode de repository `list_for_user`, jamais `list`.** Évite explicitement le piège
  connu de ce code (une méthode nommée `list` dans une classe masque l'annotation `list[...]`
  d'une méthode suivante définie dans le même corps de classe) sans avoir besoin du détour
  `import builtins` — `FavoriRepository` n'a qu'une seule méthode de lecture en liste, elle n'a
  donc pas à s'appeler `list`.
- **Ordre d'affichage des favoris : ordre d'ajout croissant (`created_at` ascendant, le plus
  ancien en premier).** La fiche exclut tout tri personnalisé au-delà de "l'ordre d'ajout" —
  décision pour lever l'ambiguïté : premier ajouté, premier affiché, non paramétrable.
- **Migration** : nouvelle révision Alembic chaînée après `259d866e1b45` (dernière révision
  existante, table `avis`).

## 3. Étapes

### Étape 1 — Modèle `Favori` et migration

- **Objectif** : créer la table `favoris` avec sa contrainte d'unicité et ses cascades, sans
  toucher aux modèles `Item`/`User` existants.
- **Fichiers touchés** :
  - `backend/app/models/favori.py` (nouveau)
  - `backend/app/models/__init__.py`
  - `backend/alembic/versions/<nouvelle_revision>_favoris_table.py` (nouveau)
- **Changements** :
  - `backend/app/models/favori.py` :
    ```python
    from datetime import datetime

    from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
    from sqlalchemy.orm import Mapped, mapped_column, relationship

    from app.models.base import Base


    class Favori(Base):
        __tablename__ = "favoris"
        __table_args__ = (
            UniqueConstraint("user_id", "item_id", name="favoris_user_id_item_id_unique"),
        )

        id: Mapped[int] = mapped_column(primary_key=True)
        user_id: Mapped[int] = mapped_column(
            ForeignKey("users.id", ondelete="CASCADE", name="favoris_user_id_fkey"),
            nullable=False,
            index=True,
        )
        item_id: Mapped[int] = mapped_column(
            ForeignKey("items.id", ondelete="CASCADE", name="favoris_item_id_fkey"),
            nullable=False,
            index=True,
        )
        created_at: Mapped[datetime] = mapped_column(
            DateTime(timezone=True), nullable=False, server_default=func.now()
        )

        item: Mapped["Item"] = relationship()
        user: Mapped["User"] = relationship()
    ```
  - `backend/app/models/__init__.py` : ajoute `from app.models.favori import Favori` et
    `"Favori"` dans `__all__`.
  - Migration (`alembic revision --autogenerate` puis relecture manuelle, `down_revision` =
    `'259d866e1b45'`) : `op.create_table('favoris', ...)` avec les deux `ForeignKeyConstraint`
    `ondelete='CASCADE'`, le `UniqueConstraint('user_id', 'item_id', ...)`, et `downgrade()` qui
    fait `op.drop_table('favoris')`.
- **Tests à écrire** : aucun test dédié au modèle seul (suivant la convention du projet — le
  modèle est vérifié indirectement par les tests de repository de l'étape 2).
- **Critères d'acceptation couverts** : aucun directement (étape de base).
- **Vérification** :

  ```bash
  docker compose run --rm backend alembic upgrade head
  docker compose run --rm backend alembic downgrade -1
  docker compose run --rm backend alembic upgrade head
  ```

### Étape 2 — Repository `FavoriRepository`

- **Objectif** : lecture/écriture de bas niveau sur la table `favoris`, avec eager loading pour
  éviter le N+1 sur `item.owner` au moment de la liste.
- **Fichiers touchés** :
  - `backend/app/repositories/favori.py` (nouveau)
  - `backend/tests/test_favori_repository.py` (nouveau)
- **Changements** :
  - `FavoriRepository.__init__(self, db: Session) -> None`
  - `get_by_user_and_item(self, user_id: int, item_id: int) -> Favori | None` :
    `select(Favori).where(Favori.user_id == user_id, Favori.item_id == item_id)`,
    `.first()`.
  - `add(self, favori: Favori) -> Favori` : `db.add` + `flush` + `refresh`, même motif que
    `ItemRepository.add`/`ReservationRepository.add`.
  - `delete(self, favori: Favori) -> None` : `db.delete` + `flush`, même motif que
    `ItemRepository.delete`.
  - `list_for_user(self, user_id: int) -> list[Favori]` :
    `select(Favori).options(selectinload(Favori.item).selectinload(Item.owner)).where(
    Favori.user_id == user_id).order_by(Favori.created_at.asc())`.
- **Tests à écrire** :
  - `test_get_by_user_and_item_renvoie_none_si_absent`
  - `test_add_puis_get_by_user_and_item_retrouve_le_favori`
  - `test_delete_supprime_le_favori`
  - `test_list_for_user_filtre_par_utilisateur` : bob et carol ont chacun un favori différent ;
    `list_for_user(bob.id)` ne renvoie que celui de bob.
  - `test_list_for_user_trie_par_created_at_ascendant` : deux favoris ajoutés dans un ordre
    connu (deuxième `created_at` forcé manuellement plus tardif), vérifie l'ordre renvoyé.
  - `test_list_for_user_charge_item_et_owner_sans_requete_supplementaire` (optionnel, via
    `db.expire_all()` puis accès à `favori.item.owner.display_name` sans lever d'erreur de
    détachement) — documente l'eager loading sans dépendre d'un compteur de requêtes absent de
    ce projet.
- **Critères d'acceptation couverts** : aucun directement (base pour US-09/US-10/US-11).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k test_favori_repository
  ```

### Étape 3 — Service `FavoriService`

- **Objectif** : appliquer les règles métier (propriétaire refusé, doublon refusé, item
  introuvable, favori introuvable) et préparer les objets prêts pour l'API.
- **Fichiers touchés** :
  - `backend/app/services/favori.py` (nouveau)
  - `backend/tests/test_favori_service.py` (nouveau)
- **Changements** :
  ```python
  from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
  from app.models.favori import Favori
  from app.models.item import Item
  from app.repositories.avis import AvisRepository
  from app.repositories.favori import FavoriRepository
  from app.repositories.item import ItemRepository


  class FavoriService:
      def __init__(
          self, favoris: FavoriRepository, items: ItemRepository, avis: AvisRepository
      ) -> None:
          self.favoris = favoris
          self.items = items
          self.avis = avis

      def _avec_reputation(self, item: Item) -> Item:
          item.note_moyenne, item.nombre_avis = self.avis.stats_for_item(item.id)
          return item

      def ajouter(self, *, user_id: int, item_id: int) -> Favori:
          item = self.items.get(item_id)
          if item is None:
              raise RessourceIntrouvable(f"Item {item_id} introuvable")
          if item.owner_id == user_id:
              raise AccesRefuse("Vous ne pouvez pas mettre votre propre materiel en favori")
          if self.favoris.get_by_user_and_item(user_id, item_id) is not None:
              raise ConflitMetier("Cet objet est deja dans vos favoris")
          return self.favoris.add(Favori(user_id=user_id, item_id=item_id))

      def retirer(self, *, user_id: int, item_id: int) -> None:
          favori = self.favoris.get_by_user_and_item(user_id, item_id)
          if favori is None:
              raise RessourceIntrouvable("Cet objet n'est pas dans vos favoris")
          self.favoris.delete(favori)

      def lister(self, *, user_id: int) -> list[Item]:
          favoris = self.favoris.list_for_user(user_id)
          return [self._avec_reputation(favori.item) for favori in favoris]
  ```
- **Tests à écrire** :
  - `test_ajouter_cree_le_favori` : item d'alice, bob l'ajoute → retrouvable ensuite via
    `get_by_user_and_item`.
  - `test_ajouter_item_inexistant_leve_ressource_introuvable`
  - `test_ajouter_son_propre_item_leve_acces_refuse`
  - `test_ajouter_deux_fois_leve_conflit_metier`
  - `test_ajouter_item_indisponible_est_autorise` : item avec `disponible=False`, l'ajout
    réussit quand même.
  - `test_retirer_favori_absent_leve_ressource_introuvable`
  - `test_retirer_favori_existant_le_supprime`
  - `test_lister_renvoie_les_items_avec_reputation` : un item avec un avis existant, vérifie
    `note_moyenne`/`nombre_avis` peuplés sur l'objet renvoyé par `lister`.
  - `test_lister_isole_par_utilisateur` (sécurité, miroir du test service de
    `mes_reservations`) : bob et carol ont chacun un favori différent ; `lister(user_id=bob.id)`
    ne contient jamais l'item favori de carol.
- **Critères d'acceptation couverts** : aucun directement (couverture dupliquée au niveau
  service ; couverture officielle à l'étape 4).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k test_favori_service
  ```

### Étape 4 — API : `POST`/`DELETE /items/{id}/favori`, `GET /favoris`

- **Objectif** : exposer les trois routes, dérivant toujours l'identité du jeton, jamais d'un
  paramètre côté client.
- **Fichiers touchés** :
  - `backend/app/api/deps.py`
  - `backend/app/routers/favoris.py` (nouveau)
  - `backend/app/main.py`
  - `backend/tests/test_favoris_api.py` (nouveau)
- **Changements** :
  - `backend/app/api/deps.py` : import `FavoriRepository`, `FavoriService` ; ajoute
    ```python
    def get_favori_service(db: DbSession) -> FavoriService:
        return FavoriService(FavoriRepository(db), ItemRepository(db), AvisRepository(db))


    FavoriServiceDep = Annotated[FavoriService, Depends(get_favori_service)]
    ```
  - `backend/app/routers/favoris.py` :
    ```python
    from fastapi import APIRouter, Path, Response

    from app.api.deps import CurrentUser, FavoriServiceDep
    from app.schemas.item import ItemRead

    router = APIRouter(tags=["favoris"])


    @router.post("/items/{item_id}/favori", status_code=201, response_class=Response)
    def ajouter_favori(
        current_user: CurrentUser, service: FavoriServiceDep, item_id: int = Path(ge=1)
    ) -> None:
        service.ajouter(user_id=current_user.id, item_id=item_id)


    @router.delete("/items/{item_id}/favori", status_code=204, response_class=Response)
    def retirer_favori(
        current_user: CurrentUser, service: FavoriServiceDep, item_id: int = Path(ge=1)
    ) -> None:
        service.retirer(user_id=current_user.id, item_id=item_id)


    @router.get("/favoris", response_model=list[ItemRead])
    def lister_favoris(
        current_user: CurrentUser, service: FavoriServiceDep
    ) -> list[ItemRead]:
        return service.lister(user_id=current_user.id)
    ```
  - `backend/app/main.py` : `from app.routers import auth, favoris, items, reservations` et
    `app.include_router(favoris.router)`.
- **Tests à écrire** (noms `test_ac_<story>_<critère>`) :
  - `test_ac_09_1_ajouter_un_favori_apparait_dans_la_liste`
  - `test_ac_09_2_ajouter_deux_fois_renvoie_409`
  - `test_ac_09_3_ajouter_son_propre_item_renvoie_403`
  - `test_ac_09_4_ajouter_sans_etre_connecte_renvoie_401`
  - `test_ac_09_5_ajouter_un_item_inexistant_renvoie_404`
  - `test_ac_10_1_retirer_un_favori_ne_l_affiche_plus`
  - `test_ac_10_2_retirer_un_favori_absent_renvoie_404`
  - `test_ac_10_3_retirer_sans_etre_connecte_renvoie_401`
  - `test_ac_11_1_lister_affiche_titre_tarif_disponibilite_reputation`
  - `test_ac_11_2_lister_sans_aucun_favori_renvoie_liste_vide`
  - `test_ac_11_3_lister_sans_etre_connecte_renvoie_401`
  - `test_ac_11_4_lister_n_affiche_jamais_les_favoris_d_un_autre_utilisateur` (sécurité)
  - `test_favori_sur_item_indisponible_est_affiche_avec_son_statut` (pas un AC numéroté, reprend
    la décision de la fiche section 7 : l'objet apparaît normalement, `disponible: false`
    visible dans la réponse).
  - **Point d'attention explicite (piège connu de la fixture `db`)** : chaque test qui enchaîne
    un `POST`/`DELETE /items/{id}/favori` puis un `GET /favoris` dans le même test doit demander
    la fixture `db: Session` et appeler `db.flush()` entre les deux appels HTTP — la fixture
    `client` partage la même session sans jamais committer entre deux requêtes
    (`autoflush=False`), donc un `GET` filtré par `WHERE user_id = ...` juste après un `POST` ne
    verrait pas la ligne insérée sans ce `flush()` explicite.
- **Critères d'acceptation couverts** : AC-09.1 à AC-09.5, AC-10.1 à AC-10.3, AC-11.1, AC-11.2,
  AC-11.4 (AC-11.3 est un comportement de redirection frontend, couvert à l'étape 5).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k "favori"
  ```

### Étape 5 — Frontend : bouton favori et page `/favoris`

- **Objectif** : permettre d'ajouter/retirer un favori depuis la page de détail d'un objet, et
  consulter la liste de ses favoris.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/favoris.py` (nouveau)
  - `frontend/app/main.py`
  - `frontend/app/templates/items/detail.html`
  - `frontend/app/templates/favoris/liste.html` (nouveau)
  - `frontend/app/templates/base.html`

> **Addendum (post-plan, à la demande de l'utilisateur pendant la recette)** : le même bouton
> cœur ajouter/retirer a été étendu à la liste `/items` (une colonne par ligne), pour voir et
> changer ses favoris sans ouvrir chaque objet. Fichiers supplémentaires touchés :
> `frontend/app/templates/items/list.html`, `frontend/app/routers/items.py`
> (`list_items_page` calcule `favoris_ids` du même user, même garde-fou 401 que pour
> `est_favori`), `frontend/app/static/style.css`. Le bouton a aussi été restylé en cœur seul
> sans chrome de bouton (classe `.bouton-favori`), sur demande explicite ("comme sur Vinted").
> Le paramètre `retour` des deux routes frontend (`ajouter_favori`/`retirer_favori`) a été
> généralisé pour accepter `"items"` en plus de `"favoris"`.
- **Changements** :
  - `api_client.py` :
    - `add_favori(self, token: str | None, item_id: int) -> None` → `self._send("POST",
      f"/items/{item_id}/favori", token=token)`.
    - `remove_favori(self, token: str | None, item_id: int) -> None` → `self._send("DELETE",
      f"/items/{item_id}/favori", token=token)`.
    - `list_favoris(self, token: str | None) -> list[dict[str, Any]]` → `self._send("GET",
      "/favoris", token=token)`.
  - `item_detail_page` (`frontend/app/routers/items.py`) doit savoir si l'item courant est déjà
    en favori pour afficher le bon bouton : ajoute un appel à `api_client.list_favoris(token)`
    (si `token` est `None`, saute l'appel et considère `est_favori = False`, même logique que la
    gestion existante de `reservations_visibles` dans cette même fonction) et calcule
    `est_favori = any(f["id"] == item_id for f in favoris)`, passé au template.
  - `frontend/app/routers/favoris.py` (nouveau) :
    ```python
    from typing import Annotated

    from fastapi import APIRouter, Form, Request
    from fastapi.responses import HTMLResponse, RedirectResponse, Response

    from app.api_client import api_client
    from app.auth import Token
    from app.templating import templates

    router = APIRouter()


    @router.get("/favoris", response_class=HTMLResponse)
    def favoris_page(request: Request, token: Token) -> HTMLResponse:
        favoris = api_client.list_favoris(token)
        return templates.TemplateResponse(request, "favoris/liste.html", {"favoris": favoris})


    @router.post("/items/{item_id}/favori")
    def ajouter_favori(
        item_id: int, token: Token, retour: Annotated[str | None, Form()] = None
    ) -> Response:
        api_client.add_favori(token, item_id)
        if retour == "favoris":
            return RedirectResponse("/favoris", status_code=303)
        return RedirectResponse(f"/items/{item_id}", status_code=303)


    @router.post("/items/{item_id}/favori/retirer")
    def retirer_favori(
        item_id: int, token: Token, retour: Annotated[str | None, Form()] = None
    ) -> Response:
        api_client.remove_favori(token, item_id)
        if retour == "favoris":
            return RedirectResponse("/favoris", status_code=303)
        return RedirectResponse(f"/items/{item_id}", status_code=303)
    ```
    (Un formulaire HTML ne peut émettre que `GET`/`POST` : la route de retrait utilise un chemin
    distinct `/retirer` plutôt que `method="delete"`, non supporté par les navigateurs — même
    contrainte déjà présente pour `annuler_reservation`, qui utilise `POST
    /reservations/{id}` plutôt qu'un `DELETE` HTML.) Les erreurs 401/403/404/409 de l'API ne sont
    pas interceptées ici : elles remontent à `api_error_page` (`frontend/app/main.py`), déjà
    responsable de rediriger un 401 vers `/connexion` (couvre AC-11.3) ; un 403/404/409 sur ces
    deux boutons ne peut survenir qu'en cas de double-clic ou d'état déjà changé dans un autre
    onglet — acceptable pour ce MVP, pas de gestion dédiée.
  - `frontend/app/main.py` : enregistre le nouveau router `favoris`.
  - `templates/items/detail.html` : sous le titre, si `current_user` et `current_user.id !=
    item.owner_id` (jamais affiché sur son propre objet) :
    ```html
    {% if current_user and current_user.id != item.owner_id %}
      {% if est_favori %}
        <form method="post" action="/items/{{ item.id }}/favori/retirer">
          <button type="submit">Retirer des favoris</button>
        </form>
      {% else %}
        <form method="post" action="/items/{{ item.id }}/favori">
          <button type="submit">Ajouter aux favoris</button>
        </form>
      {% endif %}
    {% endif %}
    ```
  - `templates/favoris/liste.html` (nouveau) : étend `base.html` ; si `favoris` non vide, un
    tableau (titre en lien vers `/items/{{ f.id }}`, tarif, "Disponible"/"Indisponible", note
    moyenne ou "Pas encore d'avis.", bouton "Retirer des favoris" avec
    `<input type="hidden" name="retour" value="favoris">`) ; sinon `<p>Aucun favori pour le
    moment.</p>` (AC-11.2).
  - `templates/base.html` : dans `nav-droite`, `{% if current_user %}` ajoute `<a
    href="/favoris">Mes favoris</a>` à côté du lien "Mes reservations" déjà présent.
- **Tests à écrire** : aucun test automatisé (pas d'infrastructure de test frontend dans ce
  projet, même constat que pour la feature mes-reservations) ; vérification par la recette
  manuelle (section 6).
- **Critères d'acceptation couverts** : AC-11.3 (redirection vers la connexion, via
  `api_error_page`), vérifiés uniquement en recette manuelle.
- **Vérification** : recette manuelle (section 6).

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-09.1 | `test_ac_09_1_ajouter_un_favori_apparait_dans_la_liste` | 4 |
| AC-09.2 | `test_ac_09_2_ajouter_deux_fois_renvoie_409` | 4 |
| AC-09.3 | `test_ac_09_3_ajouter_son_propre_item_renvoie_403` | 4 |
| AC-09.4 | `test_ac_09_4_ajouter_sans_etre_connecte_renvoie_401` | 4 |
| AC-09.5 | `test_ac_09_5_ajouter_un_item_inexistant_renvoie_404` | 4 |
| AC-10.1 | `test_ac_10_1_retirer_un_favori_ne_l_affiche_plus` | 4 |
| AC-10.2 | `test_ac_10_2_retirer_un_favori_absent_renvoie_404` | 4 |
| AC-10.3 | `test_ac_10_3_retirer_sans_etre_connecte_renvoie_401` | 4 |
| AC-11.1 | `test_ac_11_1_lister_affiche_titre_tarif_disponibilite_reputation` | 4 |
| AC-11.2 | `test_ac_11_2_lister_sans_aucun_favori_renvoie_liste_vide` | 4 |
| AC-11.3 | recette manuelle (section 6, étape 5) | 5 |
| AC-11.4 | `test_ac_11_4_lister_n_affiche_jamais_les_favoris_d_un_autre_utilisateur` | 4 |

## 5. Migration et retour arrière

- Migration réversible : `downgrade()` fait `op.drop_table('favoris')`. Aucune donnée existante
  n'est affectée (nouvelle table vide à la création, section 6.2 de la fiche).
- Retour arrière après livraison : revert des commits des étapes 1 à 5, puis `alembic downgrade`
  d'une révision pour supprimer la table. Les favoris existants seraient perdus (acceptable :
  fonctionnalité annexe, pas de donnée métier critique comme une réservation).

## 6. Recette manuelle

1. Se connecter en tant que bob. Visiter la page de détail d'un objet d'alice : le bouton
   "Ajouter aux favoris" est visible. Cliquer dessus : retour sur la même page, le bouton devient
   "Retirer des favoris".
2. Visiter `/favoris` : l'objet d'alice apparaît avec son titre, son tarif, "Disponible" et sa
   réputation (ou "Pas encore d'avis.").
3. Cliquer sur "Retirer des favoris" depuis `/favoris` : l'objet disparaît de la liste.
4. Visiter la page de détail de son propre objet (côté alice) : aucun bouton favori n'est
   affiché.
5. Retenter d'ajouter deux fois le même favori (double-clic ou deux onglets) : la deuxième
   tentative échoue silencieusement côté frontend (l'erreur 409 remonte via `api_error_page`),
   comportement accepté pour ce MVP.
6. Côté alice, rendre l'objet indisponible (`disponible=false` via modification), puis vérifier
   côté bob que l'objet reste dans `/favoris` avec la mention "Indisponible".
7. Se déconnecter et tenter de visiter `/favoris` directement : redirection vers `/connexion`
   (AC-11.3).
8. Supprimer l'objet d'alice (en tant qu'alice) alors que bob l'a en favori : vérifier que
   `/favoris` côté bob ne l'affiche plus après coup (cascade FK).
