from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.favori import Favori
from app.models.item import Item
from app.models.user import User
from app.repositories.favori import FavoriRepository


def _favori(db: Session, user: User, item: Item) -> Favori:
    favori = Favori(user_id=user.id, item_id=item.id)
    db.add(favori)
    db.flush()
    return favori


def test_get_by_user_and_item_trouve_le_favori_existant(
    db: Session, item_velo: Item, bob: User
) -> None:
    favori = _favori(db, bob, item_velo)

    resultat = FavoriRepository(db).get_by_user_and_item(bob.id, item_velo.id)

    assert resultat is not None
    assert resultat.id == favori.id


def test_get_by_user_and_item_renvoie_none_si_absent(
    db: Session, item_velo: Item, bob: User
) -> None:
    resultat = FavoriRepository(db).get_by_user_and_item(bob.id, item_velo.id)

    assert resultat is None


def test_add_persiste_le_favori(db: Session, item_velo: Item, bob: User) -> None:
    favori = Favori(user_id=bob.id, item_id=item_velo.id)

    resultat = FavoriRepository(db).add(favori)

    assert resultat.id is not None
    assert FavoriRepository(db).get_by_user_and_item(bob.id, item_velo.id) is not None


def test_delete_retire_le_favori(db: Session, item_velo: Item, bob: User) -> None:
    favori = _favori(db, bob, item_velo)

    FavoriRepository(db).delete(favori)
    db.flush()

    assert FavoriRepository(db).get_by_user_and_item(bob.id, item_velo.id) is None


def test_list_for_user_filtre_par_utilisateur(
    db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    favori_bob = _favori(db, bob, item_velo)
    _favori(db, carol, item_velo)

    resultat = FavoriRepository(db).list_for_user(bob.id)

    assert [f.id for f in resultat] == [favori_bob.id]


def test_list_for_user_trie_par_created_at_ascendant(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    # PostgreSQL fige now() pour toute la duree d'une transaction : dans la fixture de
    # test (une seule transaction non commitee), server_default=func.now() renverrait
    # la meme valeur pour les deux favoris, et le test passerait "par hasard" (l'ordre
    # physique des lignes suit l'ordre d'insertion). On fixe donc created_at explicitement,
    # et on insere en PREMIER celui dont le timestamp est le PLUS TARDIF (id le plus petit),
    # pour que seul un veritable ORDER BY created_at puisse produire le bon resultat.
    autre_item = Item(owner_id=alice.id, titre="Calculatrice", tarif_jour=Decimal("2.00"))
    db.add(autre_item)
    db.flush()

    maintenant = datetime.now(timezone.utc)
    plus_tard = Favori(
        user_id=bob.id, item_id=autre_item.id, created_at=maintenant + timedelta(minutes=5)
    )
    plus_tot = Favori(user_id=bob.id, item_id=item_velo.id, created_at=maintenant)
    db.add_all([plus_tard, plus_tot])
    db.flush()

    resultat = FavoriRepository(db).list_for_user(bob.id)

    assert [f.id for f in resultat] == [plus_tot.id, plus_tard.id]
