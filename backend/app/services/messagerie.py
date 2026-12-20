from app.core.exceptions import AccesRefuse, RessourceIntrouvable
from app.models.conversation import Conversation
from app.models.message import Message
from app.repositories.conversation import ConversationRepository
from app.repositories.item import ItemRepository


class MessagerieService:
    def __init__(self, conversations: ConversationRepository, items: ItemRepository) -> None:
        self.conversations = conversations
        self.items = items

    def _verifier_participant(self, conversation: Conversation, user_id: int) -> None:
        if user_id not in {conversation.initiateur_id, conversation.item.owner_id}:
            raise AccesRefuse("Vous ne faites pas partie de cette conversation")

    def envoyer_message(self, *, item_id: int, auteur_id: int, contenu: str) -> Message:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        if item.owner_id == auteur_id:
            raise AccesRefuse("Vous ne pouvez pas vous envoyer un message sur votre propre materiel")

        conversation = self.conversations.get_by_item_and_initiateur(item_id, auteur_id)
        if conversation is None:
            conversation = self.conversations.add(
                Conversation(item_id=item_id, initiateur_id=auteur_id)
            )

        return self.conversations.add_message(
            Message(conversation_id=conversation.id, auteur_id=auteur_id, contenu=contenu)
        )

    def repondre(self, *, conversation_id: int, auteur_id: int, contenu: str) -> Message:
        conversation = self.conversations.get(conversation_id)
        if conversation is None:
            raise RessourceIntrouvable(f"Conversation {conversation_id} introuvable")
        self._verifier_participant(conversation, auteur_id)

        return self.conversations.add_message(
            Message(conversation_id=conversation.id, auteur_id=auteur_id, contenu=contenu)
        )

    def _est_initiateur(self, conversation: Conversation, user_id: int) -> bool:
        return conversation.initiateur_id == user_id

    def _non_lus(self, conversation: Conversation, *, user_id: int) -> int:
        est_initiateur = self._est_initiateur(conversation, user_id)
        depuis = conversation.lu_initiateur_at if est_initiateur else conversation.lu_proprietaire_at
        return self.conversations.compter_messages_depuis(
            conversation.id, depuis=depuis, exclure_auteur_id=user_id
        )

    def _avec_item_titre_et_interlocuteur(
        self, conversation: Conversation, *, user_id: int
    ) -> Conversation:
        conversation.item_titre = conversation.item.titre
        if self._est_initiateur(conversation, user_id):
            conversation.autre_participant = conversation.item.owner
        else:
            conversation.autre_participant = conversation.initiateur
        conversation.non_lus = self._non_lus(conversation, user_id=user_id)
        return conversation

    def mes_conversations(self, *, user_id: int) -> list[Conversation]:
        return [
            self._avec_item_titre_et_interlocuteur(c, user_id=user_id)
            for c in self.conversations.list_for_user(user_id)
        ]

    def compter_non_lus(self, *, user_id: int) -> int:
        return sum(
            self._non_lus(c, user_id=user_id) for c in self.conversations.list_for_user(user_id)
        )

    def messages_de(self, *, conversation_id: int, user_id: int) -> list[Message]:
        conversation = self.conversations.get(conversation_id)
        if conversation is None:
            raise RessourceIntrouvable(f"Conversation {conversation_id} introuvable")
        self._verifier_participant(conversation, user_id)

        messages = self.conversations.list_messages(conversation_id)
        self.conversations.toucher_lecture(
            conversation, est_initiateur=self._est_initiateur(conversation, user_id)
        )
        return messages
