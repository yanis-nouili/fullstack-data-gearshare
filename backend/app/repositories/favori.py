from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.favori import Favori
from app.models.item import Item


class FavoriRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_user_and_item(self, user_id: int, item_id: int) -> Favori | None:
        stmt = select(Favori).where(Favori.user_id == user_id, Favori.item_id == item_id)
        return self.db.scalars(stmt).first()

    def add(self, favori: Favori) -> Favori:
        self.db.add(favori)
        self.db.flush()
        self.db.refresh(favori)
        return favori

    def delete(self, favori: Favori) -> None:
        self.db.delete(favori)
        self.db.flush()

    def list_for_user(self, user_id: int) -> list[Favori]:
        stmt = (
            select(Favori)
            .options(selectinload(Favori.item).selectinload(Item.owner))
            .where(Favori.user_id == user_id)
            .order_by(Favori.created_at.asc())
        )
        return list(self.db.scalars(stmt))
