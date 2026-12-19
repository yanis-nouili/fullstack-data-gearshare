from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.item import Item
from app.models.reservation import Reservation
from app.models.user import User
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.services.reservation import ReservationService


def _service(db: Session) -> ReservationService:
    return ReservationService(ReservationRepository(db), ItemRepository(db), AvisRepository(db))


def _reservation(
    db: Session, item: Item, borrower: User, *, debut: date, fin: date, statut: str
) -> Reservation:
    reservation = Reservation(
        item_id=item.id, borrower_id=borrower.id, date_debut=debut, date_fin=fin, statut=statut
    )
    db.add(reservation)
    db.flush()
    return reservation


def test_mes_reservations_separe_emprunts_et_prets(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    _reservation(
        db, item_velo, bob, debut=date(2030, 1, 1), fin=date(2030, 1, 5), statut="active"
    )

    emprunts_bob, prets_bob = _service(db).mes_reservations(user_id=bob.id)
    emprunts_alice, prets_alice = _service(db).mes_reservations(user_id=alice.id)

    assert len(emprunts_bob) == 1
    assert prets_bob == []
    assert emprunts_alice == []
    assert len(prets_alice) == 1


def test_mes_reservations_statut_absent_masque_annulee_par_defaut(
    db: Session, item_velo: Item, bob: User
) -> None:
    _reservation(
        db, item_velo, bob, debut=date(2030, 1, 1), fin=date(2030, 1, 5), statut="active"
    )
    _reservation(
        db, item_velo, bob, debut=date(2030, 2, 1), fin=date(2030, 2, 5), statut="annulee"
    )

    emprunts, _ = _service(db).mes_reservations(user_id=bob.id, statut=None)

    assert len(emprunts) == 1
    assert emprunts[0].statut == "active"


def test_mes_reservations_statut_explicite_annulee_la_fait_apparaitre(
    db: Session, item_velo: Item, bob: User
) -> None:
    _reservation(
        db, item_velo, bob, debut=date(2030, 1, 1), fin=date(2030, 1, 5), statut="active"
    )
    annulee = _reservation(
        db, item_velo, bob, debut=date(2030, 2, 1), fin=date(2030, 2, 5), statut="annulee"
    )

    emprunts, _ = _service(db).mes_reservations(user_id=bob.id, statut="annulee")

    assert [r.id for r in emprunts] == [annulee.id]


def test_mes_reservations_decore_item_titre_et_nom_emprunteur(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    _reservation(
        db, item_velo, bob, debut=date(2030, 1, 1), fin=date(2030, 1, 5), statut="active"
    )

    emprunts, _ = _service(db).mes_reservations(user_id=bob.id)
    _, prets = _service(db).mes_reservations(user_id=alice.id)

    assert emprunts[0].item_titre == item_velo.titre
    assert emprunts[0].emprunteur_display_name == bob.display_name
    assert prets[0].item_titre == item_velo.titre
    assert prets[0].emprunteur_display_name == bob.display_name


def test_mes_reservations_isolation_entre_deux_utilisateurs(
    db: Session, alice: User, carol: User, bob: User
) -> None:
    item_de_carol = Item(owner_id=carol.id, titre="Perceuse", tarif_jour=Decimal("5.00"))
    db.add(item_de_carol)
    db.flush()
    _reservation(
        db, item_de_carol, bob, debut=date(2030, 1, 1), fin=date(2030, 1, 5), statut="active"
    )

    emprunts_alice, prets_alice = _service(db).mes_reservations(user_id=alice.id)

    assert emprunts_alice == []
    assert prets_alice == []
