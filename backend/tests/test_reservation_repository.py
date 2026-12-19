from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.item import Item
from app.models.reservation import Reservation
from app.models.user import User
from app.repositories.reservation import ReservationRepository


def _reservation(
    db: Session, item: Item, borrower: User, *, debut: date, fin: date, statut: str
) -> Reservation:
    reservation = Reservation(
        item_id=item.id, borrower_id=borrower.id, date_debut=debut, date_fin=fin, statut=statut
    )
    db.add(reservation)
    db.flush()
    return reservation


def test_list_emprunts_filtre_par_borrower_et_statut(
    db: Session, item_velo: Item, bob: User
) -> None:
    active = _reservation(
        db, item_velo, bob, debut=date(2030, 1, 1), fin=date(2030, 1, 5), statut="active"
    )
    _reservation(
        db, item_velo, bob, debut=date(2030, 2, 1), fin=date(2030, 2, 5), statut="annulee"
    )

    resultat = ReservationRepository(db).list_emprunts(bob.id, statuts=["active"])

    assert [r.id for r in resultat] == [active.id]


def test_list_emprunts_exclut_les_reservations_dont_on_n_est_pas_emprunteur(
    db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    _reservation(
        db, item_velo, carol, debut=date(2030, 1, 1), fin=date(2030, 1, 5), statut="active"
    )

    resultat = ReservationRepository(db).list_emprunts(bob.id, statuts=["active"])

    assert resultat == []


def test_list_prets_filtre_par_owner_via_item(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    reservation = _reservation(
        db, item_velo, bob, debut=date(2030, 1, 1), fin=date(2030, 1, 5), statut="active"
    )

    resultat = ReservationRepository(db).list_prets(alice.id, statuts=["active"])

    assert [r.id for r in resultat] == [reservation.id]


def test_list_prets_exclut_les_objets_dont_on_n_est_pas_proprietaire(
    db: Session, alice: User, bob: User, carol: User
) -> None:
    item_de_carol = Item(owner_id=carol.id, titre="Perceuse", tarif_jour=Decimal("5.00"))
    db.add(item_de_carol)
    db.flush()
    _reservation(
        db, item_de_carol, bob, debut=date(2030, 1, 1), fin=date(2030, 1, 5), statut="active"
    )

    resultat = ReservationRepository(db).list_prets(alice.id, statuts=["active"])

    assert resultat == []


def test_list_emprunts_et_prets_tries_par_date_debut_desc(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    ancienne = _reservation(
        db, item_velo, bob, debut=date(2030, 1, 1), fin=date(2030, 1, 5), statut="active"
    )
    recente = _reservation(
        db, item_velo, bob, debut=date(2030, 3, 1), fin=date(2030, 3, 5), statut="active"
    )

    emprunts = ReservationRepository(db).list_emprunts(bob.id, statuts=["active"])
    prets = ReservationRepository(db).list_prets(alice.id, statuts=["active"])

    assert [r.id for r in emprunts] == [recente.id, ancienne.id]
    assert [r.id for r in prets] == [recente.id, ancienne.id]
