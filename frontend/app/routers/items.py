from typing import Annotated, Any

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.templating import templates

router = APIRouter()


@router.get("/items", response_class=HTMLResponse)
def list_items_page(request: Request) -> HTMLResponse:
    items = api_client.list_items()
    return templates.TemplateResponse(request, "items/list.html", {"items": items})


@router.get("/items/new", response_class=HTMLResponse)
def new_item_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "items/form.html", {})


@router.post("/items")
def create_item(
    request: Request,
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
    # TODO seance 5 : owner_id doit venir de l'utilisateur authentifie, pas d'une valeur fixe.
    payload = {**saisie, "description": description or None, "owner_id": 1}
    try:
        item = api_client.create_item(payload)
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
def item_detail_page(request: Request, item_id: int) -> HTMLResponse:
    item = api_client.get_item(item_id)
    reservations = api_client.list_reservations(item_id)
    return templates.TemplateResponse(
        request, "items/detail.html", {"item": item, "reservations": reservations}
    )
