from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Avis(Base):
    __tablename__ = "avis"
    __table_args__ = (
        UniqueConstraint("reservation_id", "role", name="avis_reservation_id_role_unique"),
        CheckConstraint("note BETWEEN 1 AND 5", name="avis_note_valide"),
        CheckConstraint("role IN ('emprunteur', 'proprietaire')", name="avis_role_valide"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    reservation_id: Mapped[int] = mapped_column(
        ForeignKey("reservations.id", ondelete="CASCADE", name="avis_reservation_id_fkey"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    note: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    commentaire: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    reservation: Mapped["Reservation"] = relationship(back_populates="avis")
