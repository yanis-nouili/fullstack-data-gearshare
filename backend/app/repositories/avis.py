from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.avis import Avis
from app.models.reservation import Reservation


class AvisRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, avis_id: int) -> Avis | None:
        return self.db.get(Avis, avis_id)

    def get_by_reservation_and_role(self, reservation_id: int, role: str) -> Avis | None:
        stmt = select(Avis).where(Avis.reservation_id == reservation_id, Avis.role == role)
        return self.db.scalars(stmt).first()

    def add(self, avis: Avis) -> Avis:
        self.db.add(avis)
        self.db.flush()
        self.db.refresh(avis)
        return avis

    def stats_for_item(self, item_id: int) -> tuple[float | None, int]:
        stmt = (
            select(func.avg(Avis.note), func.count(Avis.id))
            .join(Reservation, Avis.reservation_id == Reservation.id)
            .where(Reservation.item_id == item_id, Avis.role == "emprunteur")
        )
        moyenne, nombre = self.db.execute(stmt).one()
        if nombre == 0:
            return None, 0
        return round(float(moyenne), 1), nombre

    def stats_for_emprunteur(self, user_id: int) -> tuple[float | None, int]:
        stmt = (
            select(func.avg(Avis.note), func.count(Avis.id))
            .join(Reservation, Avis.reservation_id == Reservation.id)
            .where(Reservation.borrower_id == user_id, Avis.role == "proprietaire")
        )
        moyenne, nombre = self.db.execute(stmt).one()
        if nombre == 0:
            return None, 0
        return round(float(moyenne), 1), nombre
