import builtins
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.item import Item
from app.models.reservation import Reservation


class ReservationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, reservation_id: int) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def find_chevauchements(
        self, item_id: int, debut: date, fin: date
    ) -> list[Reservation]:
        """Reservations actives du meme item dont le creneau chevauche [debut, fin).

        Deux reservations jointives (l'une finit le jour ou l'autre commence) ne sont
        pas considerees en conflit : comparaisons strictes (<, >), pas (<=, >=).
        """
        stmt = select(Reservation).where(
            Reservation.item_id == item_id,
            Reservation.statut == "active",
            Reservation.date_debut < fin,
            Reservation.date_fin > debut,
        )
        return list(self.db.scalars(stmt))

    def add(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        self.db.flush()
        self.db.refresh(reservation)
        return reservation

    def list(
        self, *, skip: int = 0, limit: int = 20, item_id: int | None = None
    ) -> list[Reservation]:
        stmt = select(Reservation)
        if item_id is not None:
            stmt = stmt.where(Reservation.item_id == item_id)
        stmt = stmt.order_by(Reservation.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

    def list_emprunts(
        self, borrower_id: int, *, statuts: builtins.list[str]
    ) -> builtins.list[Reservation]:
        stmt = (
            select(Reservation)
            .options(selectinload(Reservation.item), selectinload(Reservation.borrower))
            .where(Reservation.borrower_id == borrower_id, Reservation.statut.in_(statuts))
            .order_by(Reservation.date_debut.desc())
        )
        return builtins.list(self.db.scalars(stmt))

    def list_prets(
        self, owner_id: int, *, statuts: builtins.list[str]
    ) -> builtins.list[Reservation]:
        stmt = (
            select(Reservation)
            .join(Item, Reservation.item_id == Item.id)
            .options(selectinload(Reservation.item), selectinload(Reservation.borrower))
            .where(Item.owner_id == owner_id, Reservation.statut.in_(statuts))
            .order_by(Reservation.date_debut.desc())
        )
        return builtins.list(self.db.scalars(stmt))
