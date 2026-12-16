from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.avis import Avis
from app.models.reservation import Reservation


class AvisRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, avis_id: int) -> Avis | None:
        return self.db.get(Avis, avis_id)

    def get_by_reservation(self, reservation_id: int) -> Avis | None:
        stmt = select(Avis).where(Avis.reservation_id == reservation_id)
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
            .where(Reservation.item_id == item_id)
        )
        moyenne, nombre = self.db.execute(stmt).one()
        if nombre == 0:
            return None, 0
        return round(float(moyenne), 1), nombre
