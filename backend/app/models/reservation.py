from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint(
            "statut IN ('active', 'annulee', 'terminee')", name="reservations_statut_valide"
        ),
        CheckConstraint(
            "date_fin > date_debut", name="reservations_date_fin_apres_date_debut"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id", ondelete="CASCADE", name="reservations_item_id_fkey"),
        nullable=False,
        index=True,
    )
    borrower_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", name="reservations_borrower_id_fkey"),
        nullable=False,
        index=True,
    )
    date_debut: Mapped[date] = mapped_column(Date, nullable=False)
    date_fin: Mapped[date] = mapped_column(Date, nullable=False)
    statut: Mapped[str] = mapped_column(String(20), nullable=False, default="active")

    item: Mapped["Item"] = relationship(back_populates="reservations")
    borrower: Mapped["User"] = relationship(back_populates="reservations")
    avis: Mapped["Avis | None"] = relationship(
        back_populates="reservation", cascade="all, delete-orphan", uselist=False
    )
