from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        UniqueConstraint("item_id", "initiateur_id", name="conversations_item_id_initiateur_id_unique"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id", ondelete="CASCADE", name="conversations_item_id_fkey"),
        nullable=False,
        index=True,
    )
    initiateur_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE", name="conversations_initiateur_id_fkey"),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    lu_initiateur_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lu_proprietaire_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    item: Mapped["Item"] = relationship()
    initiateur: Mapped["User"] = relationship()
