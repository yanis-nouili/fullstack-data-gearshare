from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.item import Item
from app.models.user import User
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.services.avis import AvisService
from app.services.reservation import ReservationService


def _reservation_terminee(db: Session, item: Item, borrower: User):
    reservation_service = ReservationService(ReservationRepository(db), ItemRepository(db), AvisRepository(db))
    reservation = reservation_service.creer(
        item_id=item.id, borrower_id=borrower.id, debut=date(2027, 11, 1), fin=date(2027, 11, 5)
    )
    reservation.statut = "terminee"
    db.flush()
    return reservation


def _avis_service(db: Session) -> AvisService:
    return AvisService(AvisRepository(db), ReservationRepository(db), ItemRepository(db))


def test_avis_service_cree_avis_sur_reservation_terminee(
    db: Session, item_velo: Item, bob: User
) -> None:
    reservation = _reservation_terminee(db, item_velo, bob)

    avis = _avis_service(db).creer(
        reservation.id, auteur_id=bob.id, note=4, commentaire="Tres bien"
    )

    assert avis.note == 4
    assert avis.commentaire == "Tres bien"
    assert avis.reservation_id == reservation.id


def test_avis_service_refuse_second_avis_meme_reservation(
    db: Session, item_velo: Item, bob: User
) -> None:
    reservation = _reservation_terminee(db, item_velo, bob)
    service = _avis_service(db)
    service.creer(reservation.id, auteur_id=bob.id, note=5, commentaire=None)

    with pytest.raises(ConflitMetier):
        service.creer(reservation.id, auteur_id=bob.id, note=2, commentaire=None)


def test_avis_service_refuse_si_auteur_nest_pas_emprunteur(
    db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    reservation = _reservation_terminee(db, item_velo, bob)

    with pytest.raises(AccesRefuse):
        _avis_service(db).creer(reservation.id, auteur_id=carol.id, note=3, commentaire=None)


def test_avis_service_refuse_si_reservation_pas_terminee(
    db: Session, item_velo: Item, bob: User
) -> None:
    reservation_service = ReservationService(ReservationRepository(db), ItemRepository(db), AvisRepository(db))
    reservation = reservation_service.creer(
        item_id=item_velo.id, borrower_id=bob.id, debut=date(2027, 12, 1), fin=date(2027, 12, 5)
    )

    with pytest.raises(ConflitMetier):
        _avis_service(db).creer(reservation.id, auteur_id=bob.id, note=3, commentaire=None)


def test_avis_service_leve_ressource_introuvable_si_reservation_inexistante(
    db: Session, bob: User
) -> None:
    with pytest.raises(RessourceIntrouvable):
        _avis_service(db).creer(999999, auteur_id=bob.id, note=3, commentaire=None)


def test_avis_service_proprietaire_note_emprunteur_cree_avis_role_proprietaire(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    reservation = _reservation_terminee(db, item_velo, bob)

    avis = _avis_service(db).creer(
        reservation.id, auteur_id=alice.id, note=2, commentaire="En retard"
    )

    assert avis.role == "proprietaire"
    assert avis.note == 2


def test_avis_service_refuse_second_avis_proprietaire_meme_reservation(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    reservation = _reservation_terminee(db, item_velo, bob)
    service = _avis_service(db)
    service.creer(reservation.id, auteur_id=alice.id, note=2, commentaire=None)

    with pytest.raises(ConflitMetier):
        service.creer(reservation.id, auteur_id=alice.id, note=1, commentaire=None)


def test_avis_service_emprunteur_et_proprietaire_peuvent_tous_deux_noter_la_meme_reservation(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    reservation = _reservation_terminee(db, item_velo, bob)
    service = _avis_service(db)

    avis_emprunteur = service.creer(reservation.id, auteur_id=bob.id, note=5, commentaire=None)
    avis_proprietaire = service.creer(
        reservation.id, auteur_id=alice.id, note=4, commentaire=None
    )

    assert avis_emprunteur.role == "emprunteur"
    assert avis_proprietaire.role == "proprietaire"


def test_avis_service_refuse_si_auteur_ni_proprietaire_ni_emprunteur(
    db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    reservation = _reservation_terminee(db, item_velo, bob)

    with pytest.raises(AccesRefuse):
        _avis_service(db).creer(reservation.id, auteur_id=carol.id, note=3, commentaire=None)
