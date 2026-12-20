from fastapi import APIRouter, Path

from app.api.deps import CurrentUser, MessagerieServiceDep
from app.schemas.message import ConversationRead, MessageCreate, MessageRead

router = APIRouter(tags=["messagerie"])


@router.post("/items/{item_id}/messages", response_model=MessageRead, status_code=201)
def envoyer_message(
    payload: MessageCreate,
    current_user: CurrentUser,
    service: MessagerieServiceDep,
    item_id: int = Path(ge=1),
) -> MessageRead:
    return service.envoyer_message(
        item_id=item_id, auteur_id=current_user.id, contenu=payload.contenu
    )


@router.get("/conversations", response_model=list[ConversationRead])
def mes_conversations(
    current_user: CurrentUser, service: MessagerieServiceDep
) -> list[ConversationRead]:
    return service.mes_conversations(user_id=current_user.id)


@router.post(
    "/conversations/{conversation_id}/messages", response_model=MessageRead, status_code=201
)
def repondre(
    payload: MessageCreate,
    current_user: CurrentUser,
    service: MessagerieServiceDep,
    conversation_id: int = Path(ge=1),
) -> MessageRead:
    return service.repondre(
        conversation_id=conversation_id, auteur_id=current_user.id, contenu=payload.contenu
    )


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageRead])
def lire_messages(
    current_user: CurrentUser,
    service: MessagerieServiceDep,
    conversation_id: int = Path(ge=1),
) -> list[MessageRead]:
    return service.messages_de(conversation_id=conversation_id, user_id=current_user.id)
