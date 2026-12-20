from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


@router.get("/messages", response_class=HTMLResponse)
def messagerie_page(request: Request, token: Token) -> HTMLResponse:
    conversations = api_client.list_conversations(token)
    return templates.TemplateResponse(
        request, "messagerie/liste.html", {"conversations": conversations}
    )


@router.get("/messages/{conversation_id}", response_class=HTMLResponse)
def conversation_page(
    request: Request, token: Token, conversation_id: int
) -> HTMLResponse:
    messages = api_client.get_conversation_messages(token, conversation_id)
    return templates.TemplateResponse(
        request,
        "messagerie/conversation.html",
        {"messages": messages, "conversation_id": conversation_id},
    )


@router.post("/items/{item_id}/messages")
def envoyer_message(
    request: Request, token: Token, item_id: int, contenu: Annotated[str, Form()]
) -> Response:
    try:
        message = api_client.send_item_message(token, item_id, contenu)
    except ApiError as exc:
        if exc.status_code not in (403, 422):
            raise
        item = api_client.get_item(item_id)
        reservations = api_client.list_reservations(token, item_id)
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            {"item": item, "reservations": reservations, "erreur": exc.messages()[0]},
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/messages/{message['conversation_id']}", status_code=303)


@router.post("/messages/{conversation_id}/repondre")
def repondre(
    request: Request, token: Token, conversation_id: int, contenu: Annotated[str, Form()]
) -> Response:
    try:
        api_client.reply_conversation(token, conversation_id, contenu)
    except ApiError as exc:
        if exc.status_code not in (403, 422):
            raise
        messages = api_client.get_conversation_messages(token, conversation_id)
        return templates.TemplateResponse(
            request,
            "messagerie/conversation.html",
            {
                "messages": messages,
                "conversation_id": conversation_id,
                "erreur": exc.messages()[0],
            },
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/messages/{conversation_id}", status_code=303)
