from typing import Annotated, Any

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


@router.get("/items", response_class=HTMLResponse)
def list_items_page(
    request: Request, token: Token, q: str | None = None, disponible: bool | None = None
) -> HTMLResponse:
    items = api_client.list_items(q=q, disponible=disponible)
    favoris_ids: set[int] = set()
    if token:
        try:
            favoris_ids = {f["id"] for f in api_client.list_favoris(token)}
        except ApiError as exc:
            if exc.status_code != 401:
                raise
    return templates.TemplateResponse(
        request,
        "items/list.html",
        {"items": items, "favoris_ids": favoris_ids, "q": q, "disponible": disponible},
    )


@router.get("/items/new", response_class=HTMLResponse)
def new_item_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "items/form.html", {})


@router.post("/items")
def create_item(
    request: Request,
    token: Token,
    titre: Annotated[str, Form()],
    description: Annotated[str, Form()] = "",
    tarif_jour: Annotated[float, Form()] = 0,
    disponible: Annotated[bool, Form()] = False,
) -> Response:
    saisie: dict[str, Any] = {
        "titre": titre,
        "description": description,
        "tarif_jour": tarif_jour,
        "disponible": disponible,
    }
    payload = {**saisie, "description": description or None}
    try:
        item = api_client.create_item(token, payload)
    except ApiError as exc:
        if exc.status_code != 422:
            raise
        return templates.TemplateResponse(
            request,
            "items/form.html",
            {"erreurs": exc.messages(), "saisie": saisie},
            status_code=422,
        )
    return RedirectResponse(f"/items/{item['id']}", status_code=303)


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail_page(request: Request, token: Token, item_id: int) -> HTMLResponse:
    item = api_client.get_item(item_id)
    reservations_visibles = True
    try:
        reservations = api_client.list_reservations(token, item_id)
    except ApiError as exc:
        if exc.status_code != 401:
            raise
        # Consultation de l'item publique ; la liste des reservations, elle,
        # n'est visible qu'une fois connecte.
        reservations = []
        reservations_visibles = False
    est_favori = False
    if token:
        try:
            favoris = api_client.list_favoris(token)
            est_favori = any(f["id"] == item_id for f in favoris)
        except ApiError as exc:
            if exc.status_code != 401:
                raise
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        {
            "item": item,
            "reservations": reservations,
            "reservations_visibles": reservations_visibles,
            "est_favori": est_favori,
        },
    )
