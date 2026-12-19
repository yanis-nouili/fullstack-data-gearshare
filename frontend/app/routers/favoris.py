from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


@router.get("/favoris", response_class=HTMLResponse)
def favoris_page(request: Request, token: Token) -> HTMLResponse:
    items = api_client.list_favoris(token)
    return templates.TemplateResponse(request, "favoris/liste.html", {"items": items})


def _redirection_retour(retour: str | None, item_id: int) -> Response:
    if retour == "favoris":
        return RedirectResponse("/favoris", status_code=303)
    if retour == "items":
        return RedirectResponse("/items", status_code=303)
    return RedirectResponse(f"/items/{item_id}", status_code=303)


@router.post("/items/{item_id}/favori/ajouter")
def ajouter_favori(
    token: Token, item_id: int, retour: Annotated[str | None, Form()] = None
) -> Response:
    try:
        api_client.add_favori(token, item_id)
    except ApiError as exc:
        if exc.status_code != 409:
            raise
    return _redirection_retour(retour, item_id)


@router.post("/items/{item_id}/favori/retirer")
def retirer_favori(
    token: Token, item_id: int, retour: Annotated[str | None, Form()] = None
) -> Response:
    api_client.remove_favori(token, item_id)
    return _redirection_retour(retour, item_id)
