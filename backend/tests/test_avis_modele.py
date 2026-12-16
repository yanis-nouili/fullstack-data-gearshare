from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.avis import Avis
from app.models.item import Item
from app.models.user import User
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.services.reservation import ReservationService


def _creer_reservation_terminee(db: Session, item: Item, borrower: User):
    service = ReservationService(
        ReservationRepository(db), ItemRepository(db), AvisRepository(db)
    )
    reservation = service.creer(
        item_id=item.id, borrower_id=borrower.id, debut=date(2027, 10, 1), fin=date(2027, 10, 5)
    )
    reservation.statut = "terminee"
    db.flush()
    return reservation


def test_avis_reservation_id_unique(db: Session, item_velo: Item, bob: User) -> None:
    reservation = _creer_reservation_terminee(db, item_velo, bob)
    db.add(Avis(reservation_id=reservation.id, role="emprunteur", note=5))
    db.flush()

    db.add(Avis(reservation_id=reservation.id, role="emprunteur", note=3))
    with pytest.raises(IntegrityError):
        db.flush()


@pytest.mark.parametrize("note_invalide", [0, 6])
def test_avis_note_hors_intervalle_rejetee_en_base(
    db: Session, item_velo: Item, bob: User, note_invalide: int
) -> None:
    reservation = _creer_reservation_terminee(db, item_velo, bob)
    db.add(Avis(reservation_id=reservation.id, role="emprunteur", note=note_invalide))

    with pytest.raises(IntegrityError):
        db.flush()


def test_avis_role_valide_rejetee_en_base(db: Session, item_velo: Item, bob: User) -> None:
    reservation = _creer_reservation_terminee(db, item_velo, bob)
    db.add(Avis(reservation_id=reservation.id, role="autre", note=3))

    with pytest.raises(IntegrityError):
        db.flush()


def test_avis_reservation_id_unique_par_role(db: Session, item_velo: Item, bob: User) -> None:
    reservation = _creer_reservation_terminee(db, item_velo, bob)
    db.add(Avis(reservation_id=reservation.id, role="emprunteur", note=4))
    db.add(Avis(reservation_id=reservation.id, role="proprietaire", note=2))

    db.flush()

    db.add(Avis(reservation_id=reservation.id, role="emprunteur", note=1))
    with pytest.raises(IntegrityError):
        db.flush()
