from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE", name="messages_conversation_id_fkey"),
        nullable=False,
        index=True,
    )
    auteur_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE", name="messages_auteur_id_fkey"),
        nullable=False,
        index=True,
    )
    contenu: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    conversation: Mapped["Conversation"] = relationship()
    auteur: Mapped["User"] = relationship()
