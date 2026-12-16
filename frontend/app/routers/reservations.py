from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


@router.post("/items/{item_id}/reservations")
def reserver(
    request: Request,
    item_id: int,
    token: Token,
    date_debut: Annotated[date, Form()],
    date_fin: Annotated[date, Form()],
) -> Response:
    try:
        api_client.create_reservation(token, item_id, date_debut, date_fin)
    except ApiError as exc:
        if exc.status_code not in (422, 409):
            raise
        item = api_client.get_item(item_id)
        reservations = api_client.list_reservations(token, item_id)
        if exc.status_code == 409:
            erreur = exc.messages()[0] if exc.messages() else "Ce creneau n'est pas disponible."
        else:
            messages = exc.messages()
            erreur = messages[0] if messages else "Dates invalides."
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            {
                "item": item,
                "reservations": reservations,
                "erreur": erreur,
                "saisie": {"date_debut": date_debut, "date_fin": date_fin},
                "current_user": api_client.get_current_user(token) if token else None,
            },
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}?reservation=ok", status_code=303)


@router.post("/reservations/{reservation_id}")
def annuler_reservation(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
) -> Response:
    try:
        api_client.cancel_reservation(token, reservation_id)
    except ApiError as exc:
        if exc.status_code != 409:
            raise
        item = api_client.get_item(item_id)
        reservations = api_client.list_reservations(token, item_id)
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            {
                "item": item,
                "reservations": reservations,
                "erreur": "Cette reservation est deja annulee.",
                "current_user": api_client.get_current_user(token) if token else None,
            },
            status_code=409,
        )
    return RedirectResponse(f"/items/{item_id}", status_code=303)


@router.post("/reservations/{reservation_id}/cloturer")
def cloturer_reservation(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
) -> Response:
    try:
        api_client.close_reservation(token, reservation_id)
    except ApiError as exc:
        if exc.status_code != 409:
            raise
        item = api_client.get_item(item_id)
        reservations = api_client.list_reservations(token, item_id)
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            {
                "item": item,
                "reservations": reservations,
                "erreur": "Cette reservation n'est pas active.",
                "current_user": api_client.get_current_user(token) if token else None,
            },
            status_code=409,
        )
    return RedirectResponse(f"/items/{item_id}", status_code=303)


@router.post("/reservations/{reservation_id}/avis")
def laisser_avis(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
    note: Annotated[int, Form()],
    commentaire: Annotated[str, Form()] = "",
) -> Response:
    try:
        api_client.create_avis(token, reservation_id, note, commentaire or None)
    except ApiError as exc:
        if exc.status_code not in (409, 422):
            raise
        item = api_client.get_item(item_id)
        reservations = api_client.list_reservations(token, item_id)
        messages = exc.messages()
        erreur = messages[0] if messages else "Impossible de laisser cet avis."
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            {
                "item": item,
                "reservations": reservations,
                "erreur": erreur,
                "current_user": api_client.get_current_user(token) if token else None,
            },
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}?avis=ok", status_code=303)
