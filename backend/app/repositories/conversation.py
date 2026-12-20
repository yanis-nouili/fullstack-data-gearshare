from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.conversation import Conversation
from app.models.item import Item
from app.models.message import Message


class ConversationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, conversation_id: int) -> Conversation | None:
        stmt = (
            select(Conversation)
            .options(
                selectinload(Conversation.item).selectinload(Item.owner),
                selectinload(Conversation.initiateur),
            )
            .where(Conversation.id == conversation_id)
        )
        return self.db.scalars(stmt).first()

    def get_by_item_and_initiateur(self, item_id: int, initiateur_id: int) -> Conversation | None:
        stmt = select(Conversation).where(
            Conversation.item_id == item_id, Conversation.initiateur_id == initiateur_id
        )
        return self.db.scalars(stmt).first()

    def add(self, conversation: Conversation) -> Conversation:
        self.db.add(conversation)
        self.db.flush()
        self.db.refresh(conversation)
        return conversation

    def add_message(self, message: Message) -> Message:
        self.db.add(message)
        self.db.flush()
        self.db.refresh(message)
        return message

    def list_for_user(self, user_id: int) -> list[Conversation]:
        dernier_message = (
            select(func.max(Message.created_at))
            .where(Message.conversation_id == Conversation.id)
            .scalar_subquery()
        )
        stmt = (
            select(Conversation)
            .join(Item, Conversation.item_id == Item.id)
            .options(
                selectinload(Conversation.item).selectinload(Item.owner),
                selectinload(Conversation.initiateur),
            )
            .where((Conversation.initiateur_id == user_id) | (Item.owner_id == user_id))
            .order_by(dernier_message.desc())
        )
        return list(self.db.scalars(stmt))

    def list_messages(self, conversation_id: int) -> list[Message]:
        stmt = (
            select(Message)
            .options(selectinload(Message.auteur))
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
        return list(self.db.scalars(stmt))

    def compter_messages_depuis(
        self, conversation_id: int, *, depuis: datetime | None, exclure_auteur_id: int
    ) -> int:
        stmt = select(func.count()).select_from(Message).where(
            Message.conversation_id == conversation_id,
            Message.auteur_id != exclure_auteur_id,
        )
        if depuis is not None:
            stmt = stmt.where(Message.created_at > depuis)
        return self.db.scalar(stmt) or 0

    def toucher_lecture(self, conversation: Conversation, *, est_initiateur: bool) -> None:
        maintenant = datetime.now(timezone.utc)
        if est_initiateur:
            conversation.lu_initiateur_at = maintenant
        else:
            conversation.lu_proprietaire_at = maintenant
        self.db.flush()
