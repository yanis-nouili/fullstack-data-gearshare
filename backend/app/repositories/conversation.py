from sqlalchemy import select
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
        stmt = (
            select(Conversation)
            .join(Item, Conversation.item_id == Item.id)
            .options(
                selectinload(Conversation.item).selectinload(Item.owner),
                selectinload(Conversation.initiateur),
            )
            .where((Conversation.initiateur_id == user_id) | (Item.owner_id == user_id))
            .order_by(Conversation.created_at.desc())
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
