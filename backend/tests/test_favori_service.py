from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.item import Item
from app.models.user import User
from app.repositories.avis import AvisRepository
from app.repositories.favori import FavoriRepository
from app.repositories.item import ItemRepository
from app.services.favori import FavoriService


def _favori_service(db: Session) -> FavoriService:
    return FavoriService(FavoriRepository(db), ItemRepository(db), AvisRepository(db))


def test_ajouter_un_favori_le_persiste(db: Session, item_velo: Item, bob: User) -> None:
    favori = _favori_service(db).ajouter(user_id=bob.id, item_id=item_velo.id)

    assert favori.user_id == bob.id
    assert favori.item_id == item_velo.id


def test_ajouter_deux_fois_leve_conflit_metier(db: Session, item_velo: Item, bob: User) -> None:
    service = _favori_service(db)
    service.ajouter(user_id=bob.id, item_id=item_velo.id)

    with pytest.raises(ConflitMetier):
        service.ajouter(user_id=bob.id, item_id=item_velo.id)


def test_ajouter_son_propre_item_leve_acces_refuse(
    db: Session, item_velo: Item, alice: User
) -> None:
    with pytest.raises(AccesRefuse):
        _favori_service(db).ajouter(user_id=alice.id, item_id=item_velo.id)


def test_ajouter_un_item_inexistant_leve_ressource_introuvable(db: Session, bob: User) -> None:
    with pytest.raises(RessourceIntrouvable):
        _favori_service(db).ajouter(user_id=bob.id, item_id=999999)


def test_ajouter_un_item_indisponible_est_autorise(db: Session, bob: User, alice: User) -> None:
    item = Item(
        owner_id=alice.id, titre="Materiel indisponible", tarif_jour=Decimal("5.00"), disponible=False
    )
    db.add(item)
    db.flush()

    favori = _favori_service(db).ajouter(user_id=bob.id, item_id=item.id)

    assert favori.item_id == item.id


def test_retirer_un_favori_existant_le_supprime(db: Session, item_velo: Item, bob: User) -> None:
    service = _favori_service(db)
    service.ajouter(user_id=bob.id, item_id=item_velo.id)

    service.retirer(user_id=bob.id, item_id=item_velo.id)

    assert FavoriRepository(db).get_by_user_and_item(bob.id, item_velo.id) is None


def test_retirer_un_favori_absent_leve_ressource_introuvable(
    db: Session, item_velo: Item, bob: User
) -> None:
    with pytest.raises(RessourceIntrouvable):
        _favori_service(db).retirer(user_id=bob.id, item_id=item_velo.id)


def test_lister_renvoie_les_items_decores_de_la_reputation(
    db: Session, item_velo: Item, bob: User
) -> None:
    service = _favori_service(db)
    service.ajouter(user_id=bob.id, item_id=item_velo.id)

    resultat = service.lister(user_id=bob.id)

    assert len(resultat) == 1
    assert resultat[0].id == item_velo.id
    assert resultat[0].note_moyenne is None
    assert resultat[0].nombre_avis == 0


def test_lister_isole_les_favoris_entre_utilisateurs(
    db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    service = _favori_service(db)
    service.ajouter(user_id=bob.id, item_id=item_velo.id)

    assert service.lister(user_id=carol.id) == []
